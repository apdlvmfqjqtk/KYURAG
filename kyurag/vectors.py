"""python -m kyurag.vectors 로 미리 계산한다. 서버에서는 모델을 내려받지 않는다."""

import hashlib
import sqlite3
from contextlib import closing
from functools import lru_cache

import numpy as np
import onnxruntime as ort

from .catalog import VECTOR_DB, documents, search_units

MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


@lru_cache(maxsize=2)
def encoder(local_only):
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    def model_file(name):
        return hf_hub_download(
            MODEL, "onnx/" + name, revision=REVISION, local_files_only=local_only
        )

    tokenizer = Tokenizer.from_file(model_file("tokenizer.json"))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(
        model_file("model_qint8_avx512_vnni.onnx"),
        options,
        providers=["CPUExecutionProvider"],
    )
    return tokenizer, session


def encode(texts, local_only):
    tokenizer, session = encoder(local_only)
    encoded = tokenizer.encode_batch(texts)
    ids = np.array([item.ids for item in encoded], dtype=np.int64)
    attention = np.array([item.attention_mask for item in encoded], dtype=np.int64)
    inputs = {"input_ids": ids, "attention_mask": attention}
    if any(i.name == "token_type_ids" for i in session.get_inputs()):
        inputs["token_type_ids"] = np.zeros_like(ids)
    hidden = session.run(None, inputs)[0]
    mask = attention[:, :, None].astype(np.float32)
    pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
    return pooled / np.linalg.norm(pooled, axis=1, keepdims=True).clip(min=1e-9)


def chunks(docs):
    for doc in search_units(docs):
        text = doc["content"]
        title = doc["title"]
        if "evidence" in doc:
            title += " " + doc["evidence"]["name"]
        for pos in range(0, max(1, len(text)), 400):
            passage = f"passage: {title}\n{text[pos : pos + 480]}"
            key = hashlib.sha256((REVISION + passage).encode()).hexdigest()
            yield doc["id"], key, passage
            if pos + 480 >= len(text):
                break


def build(docs, path=VECTOR_DB):
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS vectors (key TEXT PRIMARY KEY, vec BLOB NOT NULL)"
        )
        known = {key for (key,) in con.execute("SELECT key FROM vectors")}
        todo = {key: text for _, key, text in chunks(docs) if key not in known}
        # 비슷한 길이끼리 묶어 패딩을 줄이고 중단해도 완료한 배치는 재사용한다.
        keys = sorted(todo, key=lambda k: len(todo[k]))
        for i in range(0, len(keys), 12):
            batch = keys[i : i + 12]
            vectors = encode([todo[k] for k in batch], local_only=False)
            with con:
                con.executemany(
                    "INSERT OR IGNORE INTO vectors VALUES (?, ?)",
                    [(k, v.tobytes()) for k, v in zip(batch, vectors)],
                )
            if i % 120 == 0 or i + len(batch) == len(keys):
                print(f"{i + len(batch):,} / {len(keys):,}", flush=True)
        return len(keys)


class Vectors:
    def __init__(self, docs, path=VECTOR_DB):
        if not path.exists():
            raise FileNotFoundError(
                "python -m kyurag.vectors 명령으로 먼저 인덱스를 만들어 주세요."
            )
        encoder(True)
        with closing(sqlite3.connect(path)) as con:
            rows = dict(con.execute("SELECT key, vec FROM vectors"))
        # 본문이 바뀌었다면 이전 임베딩으로 검색하지 않는다.
        pairs = [
            (doc_id, np.frombuffer(rows[k], dtype=np.float32), text.partition("\n")[2])
            for doc_id, k, text in chunks(docs)
            if k in rows
        ]
        self.ids = [p[0] for p in pairs]
        self.matrix = np.array([p[1] for p in pairs])
        self.passages = [p[2] for p in pairs]
        self.map_offsets()

    def map_offsets(self):
        self.offsets = {}
        for i, key in enumerate(self.ids):
            self.offsets.setdefault(key, []).append(i)

    def score(self, question):
        return {key: value for key, (value, _) in self.rank(question).items()}

    def query(self, question):
        return encode(["query: " + question], local_only=True)[0]

    def rank(self, question, candidates=None):
        if not self.ids or (candidates is not None and not candidates):
            return {}
        query = self.query(question)
        if candidates is not None:
            # 후보가 적을 때는 필요한 문단만 복사해 한 번에 연산한다.
            indices = [i for key in candidates for i in self.offsets.get(key, ())]
            if not indices:
                return {}
            if len(indices) < len(self.ids) // 5:
                values = self.matrix[indices] @ query
            else:
                values = (self.matrix @ query)[indices]
        else:
            indices = range(len(self.ids))
            values = self.matrix @ query
        scores = {}
        for i, value in zip(indices, values):
            doc_id = self.ids[i]
            if doc_id not in scores or value > scores[doc_id][0]:
                scores[doc_id] = float(value), self.passages[i]
        return scores


if __name__ == "__main__":
    print(f"새로 색인한 구간 {build(documents()):,}개")
