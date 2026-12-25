"""공개된 본문으로만 E5 문서 벡터를 만들고 브라우저용 64차원으로 축소한다."""

from collections import defaultdict

import numpy as np

from .catalog import documents, search_units
from .pages import DEST, DIM, fingerprint
from .vectors import Vectors, build


def main():
    docs = list(documents(published=True))
    build(docs)
    vectors = Vectors(docs)
    groups = defaultdict(list)
    for key, vec in zip(vectors.ids, vectors.matrix):
        groups[key].append(vec)
    matrix = np.stack(
        [
            np.mean(groups[d["id"]], axis=0)
            for d in search_units(docs)
            if d["kind"] != "schedule"
        ]
    )
    matrix -= matrix.mean(axis=0)
    _, basis = np.linalg.eigh(matrix.T @ matrix)
    projected = matrix @ basis[:, -DIM:]
    projected /= np.linalg.norm(projected, axis=1, keepdims=True).clip(min=1e-9)
    encoded = np.round(127 * projected).clip(-127, 127).astype("int8")
    DEST.write_bytes(fingerprint() + encoded.tobytes())
    print(len(encoded), DIM, DEST.stat().st_size)


if __name__ == "__main__":
    main()
