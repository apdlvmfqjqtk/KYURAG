from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from dotenv import dotenv_values


class Settings(TestCase):
    def test_setup_keeps_search_and_other_provider_settings(self):
        from kyurag.setup_gemini import save_key

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text(
                "SEARCH=hybrid\nPROVIDER=local\nGEMINI_API_KEY=\nMODEL=some-model\n",
                encoding="utf8",
            )
            save_key(path, "test-key")
            env = dotenv_values(path)
            self.assertEqual(env["SEARCH"], "hybrid")
            self.assertEqual(env["PROVIDER"], "gemini")
            self.assertEqual(env["GEMINI_API_KEY"], "test-key")
            self.assertEqual(env["MODEL"], "")
            with self.assertRaises(ValueError):
                save_key(path, "name\nSEARCH=keyword")
            self.assertEqual(dotenv_values(path), env)

    def test_new_file(self):
        from kyurag.setup_gemini import save_key

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            save_key(path, "test-only")
            self.assertEqual(dotenv_values(path)["GEMINI_API_KEY"], "test-only")
