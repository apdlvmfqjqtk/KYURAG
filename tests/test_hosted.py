import os
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx

from app import create_app


class Hosted(IsolatedAsyncioTestCase):
    @patch.dict(os.environ, KYURAG_HOSTED="1", KYURAG_PASSWORD="")
    def test_missing_password_prevents_public_access(self):
        with self.assertRaisesRegex(ValueError, "KYURAG_PASSWORD"):
            create_app(search="keyword")

    @patch.dict(os.environ, KYURAG_HOSTED="1", KYURAG_PASSWORD="server-only-fixture")
    async def test_hosted_chat_requires_login_but_health_probe_does_not(self):
        app = create_app(provider="local", search="keyword")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://test"
        ) as client:
            health = await client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertNotIn("server-only-fixture", health.text)
            home = await client.get("/")
            self.assertEqual(home.status_code, 401)
            self.assertIn("Basic", home.headers["www-authenticate"])
            question = {"question": "건양대학교 와이파이 비밀번호"}
            for auth in (
                None,
                ("kyurag", "incorrect"),
                ("wrong", "server-only-fixture"),
            ):
                denied = await client.post("/chat", json=question, auth=auth)
                self.assertEqual(denied.status_code, 401)
            ok = await client.post(
                "/chat", json=question, auth=("kyurag", "server-only-fixture")
            )
            self.assertEqual(ok.status_code, 200)
            self.assertIn("스마트키", ok.json()["answer"])
