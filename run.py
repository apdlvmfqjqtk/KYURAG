"""로컬 서버가 준비되면 브라우저를 연다. 이미 실행 중인 KYURAG는 재사용한다."""

import argparse
import asyncio
import sys
import threading
import time
import webbrowser

import httpx
import uvicorn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--check", action="store_true", help="데이터와 모델 상태만 확인"
    )
    args = parser.parse_args()
    if args.check:
        from app import app

        engine = app.state.engine
        mode = "hybrid" if engine.vectors else "keyword"
        print(
            f"KYURAG | 자료 {len(engine.docs):,}건 | 최근 공지 {engine.latest} | {mode}"
        )
        return

    url = f"http://127.0.0.1:{args.port}/"

    def ready():
        try:
            return (
                httpx.get(url + "health", timeout=1, trust_env=False).json().get("app")
                == "KYURAG"
            )
        except (httpx.HTTPError, ValueError, AttributeError):
            return False

    def open_when_ready():
        for _ in range(60):
            if ready():
                webbrowser.open(url)
                return
            time.sleep(0.25)

    print("KYURAG", url, flush=True)
    if ready():
        if not args.no_browser:
            webbrowser.open(url)
        return
    if not args.no_browser:
        threading.Thread(target=open_when_ready, daemon=True).start()
    config = uvicorn.Config("app:app", host="127.0.0.1", port=args.port)
    # Windows Proactor에서는 브라우저가 먼저 연결을 끊을 때 accept가 중단되기도 한다.
    factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    with asyncio.Runner(loop_factory=factory) as runner:
        runner.run(uvicorn.Server(config).serve())


if __name__ == "__main__":
    main()
