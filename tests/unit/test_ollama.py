"""Ollama transport preserves preference parsing and reports model failures."""

import unittest
from unittest.mock import Mock, patch

from src.api.preview_schemas import ChatState


class OllamaTests(unittest.TestCase):
    def test_preflight_requires_installed_selected_model(self):
        from src.llm.ollama import check_ollama

        response = Mock()
        response.json.return_value = {"models": [{"name": "qwen3:4b", "digest": "sha256:test"}]}
        with patch.dict("os.environ", {"OLLAMA_MODEL": "qwen3:4b"}):
            with patch("requests.Session") as factory:
                factory.return_value.__enter__.return_value.get.return_value = response
                self.assertEqual(check_ollama()["model"], "qwen3:4b")
                response.json.return_value = {"models": []}
                with self.assertRaisesRegex(RuntimeError, "ollama pull"):
                    check_ollama()

    def test_parses_local_json_and_preserves_context(self):
        from src.llm.ollama import OllamaQwen

        response = Mock()
        response.json.return_value = {"message": {"content": '{"year_min":2024}'}}
        with patch("requests.Session") as factory:
            factory.return_value.__enter__.return_value.post.return_value = response
            result = OllamaQwen().parse("films in 2024", ChatState(), ["The Matrix"])
            session = factory.return_value.__enter__.return_value
            args, kwargs = session.post.call_args
            self.assertEqual(args[0], "http://127.0.0.1:11434/api/chat")
            self.assertFalse(session.trust_env)
            self.assertIn("The Matrix", kwargs["json"]["messages"][1]["content"])
            self.assertFalse(kwargs["json"]["stream"])
            schema = kwargs["json"]["format"]
            self.assertFalse(schema["additionalProperties"])
            self.assertNotIn("Pixar", schema["properties"]["genres_all"]["items"]["enum"])
            self.assertIn("company_name", schema["properties"])
            self.assertEqual(result, {"year_min": 2024})

    def test_rejects_non_object_model_output(self):
        from src.llm.ollama import OllamaQwen

        response = Mock()
        response.json.return_value = {"message": {"content": "[]"}}
        with patch("requests.Session") as factory:
            factory.return_value.__enter__.return_value.post.return_value = response
            with self.assertRaises(RuntimeError):
                OllamaQwen().parse("films", ChatState(), [])


if __name__ == "__main__":
    unittest.main()
