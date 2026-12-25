"""PDF, 한글, 이미지 원문에서 출처 위치를 보존한 텍스트를 만든다."""

import hashlib
import io
import re
import struct
import tempfile
import zipfile
import zlib
from functools import lru_cache
from pathlib import Path

from .catalog import ROOT
from .normalize import normalize_text

MAX_FILE = 32 * 1024 * 1024
MAX_INFLATED = 128 * 1024 * 1024
MAX_PIXELS = 60_000_000
IMAGES = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".webp", ".bmp", ".gif"}


def part(text, location, method, confidence=None):
    record = {"text": normalize_text(text), "location": location, "method": method}
    if confidence is not None:
        record["confidence"] = round(float(confidence), 3)
    return record


@lru_cache(maxsize=1)
def recognizer():
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

    return RapidOCR(
        params={
            "Det.ocr_version": OCRVersion.PPOCRV5,
            "Det.model_type": ModelType.MOBILE,
            "Rec.lang_type": LangRec.KOREAN,
            "Rec.ocr_version": OCRVersion.PPOCRV5,
            "Rec.model_type": ModelType.MOBILE,
            "EngineConfig.onnxruntime.intra_op_num_threads": 3,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            "Global.use_cls": False,
            "Global.log_level": "warning",
            "Global.model_root_dir": str(ROOT / "cache/rapid"),
        }
    )


def public_qr(value):
    # 외부 링크를 방문하지 않고, 별도 로그인 정보나 쿼리가 없는 HTTPS 주소만 남긴다.
    return bool(
        re.fullmatch(
            r"https://(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,24}(?:/[\w./~-]{0,180})?", value
        )
    )


def recognize(image, location):
    from PIL import ImageOps

    if image.width * image.height > MAX_PIXELS:
        raise ValueError("image_too_large")
    if min(image.size) < 25:
        return
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((2600, 5000))
    # 긴 세로 포스터는 작은 글씨가 사라지지 않게 겹쳐서 인식한다.
    rows, confidence = [], []
    for top in range(0, image.height, 1850):
        tile = image.crop((0, top, image.width, min(top + 2000, image.height)))
        result = recognizer()(tile, use_cls=False)
        if result.txts:
            for line, score in zip(result.txts, result.scores):
                text = normalize_text(line)
                if not text or score < 0.60 or (top and text in rows[-4:]):
                    continue
                rows.append(text)
                confidence.append(float(score))
        if top + 2000 >= image.height:
            break
    if rows:
        yield part("\n".join(rows), location, "ocr", sum(confidence) / len(confidence))
    elif min(image.size) >= 70 and max(image.size) <= 1600:
        import cv2
        import numpy as np

        value, _, _ = cv2.QRCodeDetector().detectAndDecode(
            np.asarray(image.convert("L"))
        )
        if public_qr(value):
            yield part("QR 코드 · " + value, location, "qr")


def large_png(path):
    """대형 PNG를 한 번에 메모리에 펼치지 않고 축소한다."""
    with path.open("rb") as f:
        header = f.read(24)
    if len(header) < 24 or not header.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid_png")
    width, height = struct.unpack(">II", header[16:])
    return bounded_thumbnail(path, width, height)


def bounded_thumbnail(path, width, height):
    import pyvips
    from PIL import Image

    if max(width, height) > 50000 or width * height > 300_000_000:
        raise ValueError("image_limit")
    small = pyvips.Image.thumbnail_buffer(
        path.read_bytes(), 2600, height=5000, size="down"
    )
    with Image.open(io.BytesIO(small.write_to_buffer(".png"))) as im:
        return im.convert("RGB")


def image_parts(source, label):
    from PIL import Image, ImageSequence

    if isinstance(source, Path) and source.suffix.lower() == ".png":
        with source.open("rb") as f:
            header = f.read(24)
        if len(header) == 24 and header.startswith(b"\x89PNG\r\n\x1a\n"):
            width, height = struct.unpack(">II", header[16:])
            if width * height > MAX_PIXELS:
                yield from recognize(large_png(source), label)
                return
    with Image.open(source) as image:
        if image.format == "JPEG" and image.width * image.height > MAX_PIXELS:
            image.draft("RGB", (2000, 2400))
        count = getattr(image, "n_frames", 1)
        if (
            isinstance(source, Path)
            and count == 1
            and image.format == "WEBP"
            and image.width * image.height > MAX_PIXELS
        ):
            yield from recognize(
                bounded_thumbnail(source, image.width, image.height), label
            )
            return
        if (
            image.width * image.height > MAX_PIXELS
            or count > 500
            or image.width * image.height * count > 200_000_000
        ):
            raise ValueError("image_limit")
        seen = set()
        for n, frame in enumerate(ImageSequence.Iterator(image), 1):
            if count > 1:
                key = hashlib.sha256(frame.convert("RGB").tobytes()).digest()
                if key in seen:
                    continue
                seen.add(key)
            name = label if n == 1 else f"{label} · {n}프레임"
            yield from recognize(frame, name)


def pdf_parts(path):
    import pypdfium2 as pdfium

    with pdfium.PdfDocument(path) as pdf:
        if len(pdf) > 300:
            raise ValueError("pdf_page_limit")
        for index in range(len(pdf)):
            label = f"{index + 1}쪽"
            page = pdf[index]
            try:
                tp = page.get_textpage()
                text = normalize_text(tp.get_text_bounded())
                tp.close()
                if text:
                    yield part(text, label, "pdf")
                width, height = page.get_size()
                area = width * height
                if min(width, height) <= 0:
                    raise ValueError("bad_pdf_dimensions")
                # 페이지 번호만 텍스트이고 나머지가 포스터인 혼합 PDF도 읽는다.
                images = page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE])
                has_scan = any(
                    abs((x2 - x1) * (y2 - y1)) > 0.25 * area
                    for x1, y1, x2, y2 in (o.get_bounds() for o in images)
                )
                if not text or has_scan:
                    bitmap = page.render(scale=min(3, 2600 / max(width, height)))
                    try:
                        for scan in recognize(bitmap.to_pil(), label):
                            if scan["text"] not in text:
                                yield scan
                    finally:
                        bitmap.close()
            finally:
                page.close()


def hwp_text(data):
    """HWP 5 레코드 중 문단 텍스트(67)만 읽고 8단위 제어문자를 건너뛴다."""
    pos = 0
    lines = []
    while pos < len(data):
        if pos + 4 > len(data):
            raise ValueError("truncated_header")
        header = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        size = header >> 20
        if size == 4095:
            if pos + 4 > len(data):
                raise ValueError("truncated_size")
            size = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        end = pos + size
        if end > len(data):
            raise ValueError("truncated_record")
        if (header & 1023) == 67:
            text = data[pos:end].decode("utf-16le", "replace")
            text = re.sub(
                r"[\x01-\x09\x0b\x0c\x0e-\x17].{7}", " ", text, flags=re.DOTALL
            )
            lines.append(re.sub(r"[\x00-\x1f]", " ", text).strip())
        pos = end
    return normalize_text("\n".join(lines))


def sections(name):
    return int(re.search(r"section(\d+)", name, re.IGNORECASE)[1])


def hwp_parts(path):
    import olefile

    remaining = MAX_INFLATED
    with olefile.OleFileIO(str(path)) as doc:
        header = doc.openstream("FileHeader").read(40)
        if (
            not header.startswith(b"HWP Document File")
            or len(header) < 40
            or header[35] != 5
        ):
            raise ValueError("unsupported_hwp_version")
        flags = struct.unpack_from("<I", header, 36)[0]
        if flags & 6:
            raise ValueError("protected_hwp")
        streams = ["/".join(entry) for entry in doc.listdir()]
        body = sorted(
            (n for n in streams if re.fullmatch(r"BodyText/Section\d+", n)),
            key=sections,
        )
        images = [
            n
            for n in streams
            if n.startswith("BinData/") and Path(n).suffix.lower() in IMAGES
        ]
        for name in body + images:
            data = doc.openstream(name).read()
            if flags & 1:
                decoder = zlib.decompressobj(-15)
                try:
                    inflated = decoder.decompress(data, remaining + 1)
                    if not decoder.eof:
                        raise ValueError("hwp_decompression_limit")
                    data = inflated
                except zlib.error:
                    if name in body:
                        raise
            remaining -= len(data)
            if remaining < 0:
                raise ValueError("hwp_size_limit")
            if name in body:
                yield part(hwp_text(data), f"{sections(name) + 1}구역", "hwp")
            else:
                yield from image_parts(io.BytesIO(data), Path(name).name)


def hwpx_parts(path):
    from defusedxml import ElementTree

    with zipfile.ZipFile(path) as z:
        if (
            len(z.infolist()) > 2500
            or sum(f.file_size for f in z.infolist()) > MAX_INFLATED
        ):
            raise ValueError("hwpx_size_limit")
        names = z.namelist()
        body = sorted(
            (
                n
                for n in names
                if re.fullmatch(r"Contents/section\d+\.xml", n, re.IGNORECASE)
            ),
            key=sections,
        )
        for name in body:
            root = ElementTree.fromstring(z.read(name))
            rows = []
            for node in root.iter():
                tag = node.tag.rsplit("}", 1)[-1]
                if tag in ("p", "lineBreak", "tc"):
                    rows.append("\n")
                if tag == "t" and node.text:
                    rows.append(node.text)
                if tag == "tab":
                    rows.append(" ")
            yield part("".join(rows), f"{sections(name) + 1}구역", "hwpx")
        for name in names:
            if name.startswith("BinData/") and Path(name).suffix.lower() in IMAGES:
                yield from image_parts(io.BytesIO(z.read(name)), Path(name).name)


def zip_parts(path):
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as temp:
        if (
            len(z.infolist()) > 100
            or sum(i.file_size for i in z.infolist()) > MAX_INFLATED
        ):
            raise ValueError("zip_limit")
        for n, entry in enumerate(z.infolist()):
            suffix = Path(entry.filename).suffix.lower()
            if entry.is_dir() or suffix not in IMAGES | {".pdf", ".hwpx", ".hwp"}:
                continue
            if entry.file_size > MAX_FILE:
                raise ValueError("file_size_limit")
            # 압축 안의 파일 경로를 디스크 경로로 사용하지 않는다.
            member = Path(temp) / (str(n) + suffix)
            member.write_bytes(z.read(entry))
            try:
                for item in extract_file(member):
                    yield {
                        **item,
                        "location": entry.filename + " · " + item["location"],
                    }
            except ValueError as err:
                if str(err) != "no_text":
                    raise


def extract_file(path):
    path = Path(path)
    if not 0 < path.stat().st_size <= MAX_FILE:
        raise ValueError("file_size_limit")
    ext = path.suffix.lower()
    if ext in IMAGES:
        result = image_parts(path, "이미지")
    elif ext == ".pdf":
        result = pdf_parts(path)
    elif ext == ".hwp":
        result = hwp_parts(path)
    elif ext == ".hwpx":
        result = hwpx_parts(path)
    elif ext == ".zip":
        result = zip_parts(path)
    else:
        raise ValueError("unsupported_format")
    parts = [record for record in result if record["text"]]
    if not parts:
        raise ValueError("no_text")
    return parts
