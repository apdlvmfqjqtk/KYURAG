"""로컬에서 실행하는 KYURAG API."""

import os
import re
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

from dotenv import dotenv_values
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from kyurag.catalog import ROOT, summary
from kyurag.generation import configured
from kyurag.public import PublicGenerator
from kyurag.search import Search, compact

OBJECTS = ROOT / "cache/media/objects"
KST = timezone(timedelta(hours=9))


def settings():
    return {**dotenv_values(ROOT / ".env", encoding="utf-8-sig"), **os.environ}


def preview_path(item):
    digest = item.get("digest", "")
    ext = Path(item["name"]).suffix.lower()
    if (
        item.get("local")
        or ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf")
        or not re.fullmatch("[0-9a-f]{64}", digest)
    ):
        return None
    path = OBJECTS / (digest + ext)
    if path.is_file() and path.resolve().is_relative_to(OBJECTS.resolve()):
        return path


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)
    scope: Literal["all", "guide", "notice", "schedule", "files"] = "all"


def hosted_access():
    if os.environ.get("KYURAG_HOSTED") != "1":
        return []
    password = os.environ.get("KYURAG_PASSWORD", "").strip()
    if not password or not password.isascii():
        raise ValueError("호스팅에는 KYURAG_PASSWORD 설정이 필요합니다.")

    def require_login(
        request: Request,
        credentials: Annotated[
            HTTPBasicCredentials | None, Depends(HTTPBasic(auto_error=False))
        ],
    ):
        if request.url.path == "/health" and request.method == "GET":
            return
        if not (
            credentials
            and credentials.username == "kyurag"
            and secrets.compare_digest(credentials.password.encode(), password.encode())
        ):
            raise HTTPException(
                401,
                "로그인이 필요합니다.",
                headers={"WWW-Authenticate": 'Basic realm="KYURAG"'},
            )

    return [Depends(require_login)]


def create_app(provider=None, search=None, today=None):
    app = FastAPI(title="KYURAG", version="2.0", dependencies=hosted_access())
    public = PublicGenerator() if os.environ.get("KYURAG_PUBLIC") == "1" else None
    if public:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["https://apdlvmfqjqtk.github.io"],
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    engine = Search(search or settings().get("SEARCH", "auto"))
    app.state.engine = engine

    def current_generator():
        env = settings()
        requested = provider or env.get("PROVIDER") or "gemini"
        return requested, configured(requested, env)

    counts = Counter(d["kind"] for d in engine.docs.values())
    materials = Counter(f["status"] for d in engine.docs.values() for f in d["files"])
    boards = list(
        dict.fromkeys(d["board"] for d in engine.docs.values() if d["kind"] == "notice")
    )

    @app.get("/")
    def index():
        return FileResponse(ROOT / "static/index.html")

    @app.get("/health")
    def health():
        requested, generator = current_generator()
        return {
            "app": "KYURAG",
            "status": "ok",
            "requested_provider": requested,
            "llm_mode": generator.provider if generator else "local",
            "model": generator.model if generator else None,
            "vector_chunks": len(engine.vectors.ids) if engine.vectors else 0,
            "counts": counts,
            "materials": materials,
            "boards": boards,
            "search": "hybrid" if engine.vectors else "keyword",
            "latest": engine.latest,
            "today": today or datetime.now(KST).date(),
        }

    @app.get("/api/notices")
    def notices(
        q: str = Query("", max_length=100),
        board: str = "",
        offset: int = Query(0, ge=0),
        limit: int = Query(20, ge=1, le=100),
    ):
        keyword = compact(q)
        matches = [
            d
            for d in engine.notices
            if (not board or d["board"] == board)
            and (not keyword or keyword in engine.text[d["id"]][0])
        ]
        return {
            "items": [summary(d) for d in matches[offset : offset + limit]],
            "total": len(matches),
        }

    @app.get("/api/documents/{doc_id}")
    def document(doc_id: str):
        if doc_id not in engine.docs:
            raise HTTPException(404, "자료를 찾지 못했어요.")
        doc = engine.docs[doc_id]
        files = []
        for i, item in enumerate(doc["files"]):
            record = {
                k: item[k] for k in ("name", "status", "parts", "local") if k in item
            }
            if preview_path(item):
                record["preview"] = f"/api/documents/{doc_id}/preview/{i}"
            files.append(record)
        return {**summary(doc), "content": doc["content"], "files": files}

    @app.get("/api/documents/{doc_id}/preview/{index}")
    def preview(doc_id: str, index: int):
        files = engine.docs.get(doc_id, {}).get("files", [])
        if 0 <= index < len(files) and (path := preview_path(files[index])):
            return FileResponse(path, headers={"X-Content-Type-Options": "nosniff"})
        raise HTTPException(404, "미리 볼 수 없는 이미지입니다.")

    @app.get("/api/calendar")
    def calendar():
        return {"events": engine.events}

    @app.post("/chat")
    def chat(payload: Question):
        requested, generator = current_generator()
        result = engine.answer(
            payload.question,
            payload.scope,
            today or datetime.now(KST).date(),
            public.bind(generator) if public and generator else generator,
        )
        if requested != "local" and not generator and result["sources"]:
            result["fallback"] = "not_configured"
        return result

    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    return app


app = create_app()
