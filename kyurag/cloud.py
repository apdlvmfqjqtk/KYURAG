"""무료 서버의 검색용 E5 모델과 공개 문단 벡터. 빌드할 때만 모델을 내려받는다."""

import hashlib
import sqlite3
import sys
from contextlib import closing
from threading import Lock

import httpx
import numpy as np
import onnxruntime as ort

from .catalog import ROOT, VECTOR_DB, documents
from .vectors import MODEL, REVISION, Vectors, chunks

FILES = {
    "sentencepiece.bpe.model": "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
    "onnx/model_qint8_avx512_vnni.onnx": "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
}
MODEL_DIR = ROOT / "cache/cloud"
INDEX = ROOT / "data/passages.e5"


def download():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for filename, digest in FILES.items():
        dest = MODEL_DIR / filename.split("/")[-1]
        url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{filename}"
        with httpx.stream("GET", url, follow_redirects=True, timeout=90) as r:
            r.raise_for_status()
            with dest.with_suffix(".part").open("wb") as target:
                for block in r.iter_bytes():
                    target.write(block)
        tmp = dest.with_suffix(".part")
        with tmp.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"모델 파일 검증 실패 {filename}")
        tmp.replace(dest)


def fingerprint(parts):
    return hashlib.sha256("".join(k for _, k, _ in parts).encode()).digest()


def export():
    parts = list(chunks(documents(published=True)))
    with closing(sqlite3.connect(VECTOR_DB)) as db:
        rows = dict(db.execute("SELECT key, vec FROM vectors"))
    matrix = np.stack([np.frombuffer(rows[k], dtype=np.float32) for _, k, _ in parts])
    INDEX.write_bytes(fingerprint(parts) + matrix.astype("<f2").tobytes())
    print("E5", matrix.shape, INDEX.stat().st_size)


class CloudVectors(Vectors):
    def __init__(self, docs):
        import sentencepiece

        parts = list(chunks(docs))
        with INDEX.open("rb") as f:
            if f.read(32) != fingerprint(parts):
                raise ValueError(
                    "공개 문서와 벡터가 다릅니다. python -m kyurag.cloud export"
                )
            self.matrix = (
                np.fromfile(f, dtype="<f2").reshape(len(parts), 384).astype(np.float32)
            )
        self.ids = [doc for doc, _, _ in parts]
        self.passages = [text.partition("\n")[2] for _, _, text in parts]
        self.map_offsets()
        self.lock = Lock()
        self.tokenizer = sentencepiece.SentencePieceProcessor(
            model_file=str(MODEL_DIR / "sentencepiece.bpe.model")
        )
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False
        opts.enable_mem_pattern = False
        opts.add_session_config_entry("session.disable_prepacking", "1")
        self.session = ort.InferenceSession(
            str(MODEL_DIR / "model_qint8_avx512_vnni.onnx"),
            opts,
            providers=["CPUExecutionProvider"],
        )
        self.token_type = any(
            i.name == "token_type_ids" for i in self.session.get_inputs()
        )

    def token_ids(self, q):
        # XLM-R의 시작/종료/미등록 문자와 SentencePiece 어휘 번호 차이를 맞춘다.
        ids = self.tokenizer.encode("query: " + q)
        return [0] + [i + 1 if i else 3 for i in ids[:254]] + [2]

    def query(self, question):
        with self.lock:
            ids = np.asarray([self.token_ids(question)], dtype=np.int64)
            inputs = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
            if self.token_type:
                inputs["token_type_ids"] = np.zeros_like(ids)
            vector = self.session.run(None, inputs)[0][0].mean(axis=0)
            return vector / max(np.linalg.norm(vector), 1e-9)


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        export()
    elif sys.argv[1:] == ["download"]:
        download()
    else:
        raise SystemExit("python -m kyurag.cloud export | download")
