"""OFL 글꼴에서 첫 화면에 필요한 문자만 추출하고 별도의 가족 이름으로 배포한다."""

import gzip
import json
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
static = ROOT / "static"
vendor = static / "vendor"
text = "".join(
    (static / p).read_text(encoding="utf8")
    for p in ["index.html", "app.js", "demo.html"]
)
notices = json.loads(
    gzip.decompress((ROOT / "data/konyang_notices.json.gz").read_bytes())
)
text += "".join(
    d["title"] for d in sorted(notices, key=lambda d: d["date"], reverse=True)[:15]
)
font = TTFont(vendor / "font.woff2")
options = subset.Options()
options.name_IDs = ["*"]
options.name_languages = ["*"]
extract = subset.Subsetter(options=options)
extract.populate(unicodes=sorted(set(map(ord, text)) | set(range(32, 127))))
extract.subset(font)
for table in (font["name"],):
    for record in table.names:
        if record.nameID in {1, 3, 4, 6, 16, 17, 25}:
            name = (
                record.toUnicode()
                .replace("Pretendard Variable", "KYU UI")
                .replace("PretendardVariable", "KyuUI")
                .replace("Pretendard", "KyuUI")
                .replace("프리텐다드", "KYU UI")
            )
            record.string = name.encode(record.getEncoding())
font.flavor = "woff2"
font.save(vendor / "kyu-ui.woff2")
