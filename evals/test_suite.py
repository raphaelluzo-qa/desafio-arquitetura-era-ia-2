import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import suite  # noqa: E402


class ProviderCallOrderingTests(unittest.TestCase):
    def test_cached_tokens_uses_newest_provider_call(self):
        newest = {"id": "000-new", "cached_tokens": 1408, "input_tokens": 1659}
        older = {"id": "fff-old", "cached_tokens": 0, "input_tokens": 1637}
        ctx = {"log": []}

        with patch.object(suite, "answer_calls", return_value=[newest, older]):
            suite.step_provider_cached_tokens({"min": 1024}, ctx)

        self.assertIs(ctx["log"][0]["last_answer_call"], newest)

    def test_no_new_call_compares_ids_without_sorting_them(self):
        older = {"id": "fff-old"}
        newest = {"id": "000-new"}
        response = {"answer": "Resposta do cache", "sources": [], "origin": "exact_cache"}
        step = {
            "token": "tok-ana",
            "question": "Qual o valor do vale-refeição?",
            "expect": {"no_new_answer_call": True},
        }

        with (
            patch.object(suite, "answer_calls", side_effect=[[older], [newest, older]]),
            patch.object(suite, "http", return_value=(200, response)),
            self.assertRaisesRegex(suite.Failed, "1 chamada"),
        ):
            suite.step_ask(step, {"log": []})


if __name__ == "__main__":
    unittest.main()
