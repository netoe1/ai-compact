"""Testes de regressão automatizados para tokenizer.py (Fase 4)."""

from __future__ import annotations

import types
import unittest
from unittest.mock import patch

from protocol import load_dictionaries
from tokenizer import (
    TokenReport,
    compare_texts,
    count_tokens,
    estimate_offline_tokens,
    evaluate_compact_message,
    format_token_report,
)


class TestTokenizer(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = load_dictionaries()

    def test_offline_estimator_is_deterministic_and_handles_empty(self) -> None:
        self.assertEqual(estimate_offline_tokens(""), 0)
        text = "Resumir Relatório trimestral | Foco: clareza, concisão."
        first = estimate_offline_tokens(text)
        second = estimate_offline_tokens(text)
        self.assertEqual(first, second)
        self.assertGreater(first, 0)

    def test_count_tokens_uses_tiktoken_when_available_via_mock(self) -> None:
        fake_encoding = types.SimpleNamespace(encode=lambda s: list(range(len(s.split()))))
        fake_tiktoken = types.SimpleNamespace(get_encoding=lambda name: fake_encoding)

        with patch("tokenizer.importlib.import_module", return_value=fake_tiktoken):
            tokens, backend = count_tokens("um dois tres quatro", encoding_name="cl100k_base")
            self.assertEqual(tokens, 4)
            self.assertEqual(backend, "tiktoken (cl100k_base)")

    def test_count_tokens_falls_back_offline_when_tiktoken_missing(self) -> None:
        with patch("tokenizer.importlib.import_module", side_effect=ImportError("no tiktoken")):
            tokens, backend = count_tokens("Resumir relatório")
            self.assertEqual(backend, "offline-estimator")
            self.assertEqual(tokens, estimate_offline_tokens("Resumir relatório"))

    def test_recommendation_boundaries(self) -> None:
        # Mock para controlar exatamente original_tokens e compact_tokens nas fronteiras
        cases = [
            # (orig, comp, expected_recommended)
            (100, 85, True),   # exatamente 15.0% e 15 tokens -> True
            (30, 25, True),    # 16.67% e exatamente 5 tokens -> True
            (34, 29, False),   # 14.71% (< 15%) e 5 tokens -> False
            (20, 16, False),   # 20.0% e 4 tokens (< 5) -> False
            (0, 0, False),     # divisão por zero segura -> False
        ]
        for orig, comp, expected in cases:
            with self.subTest(orig=orig, comp=comp):
                with patch(
                    "tokenizer.count_tokens",
                    side_effect=[(orig, "mock"), (comp, "mock")],
                ):
                    report = compare_texts("orig", "comp")
                    self.assertIs(report.recommended, expected)

    def test_evaluate_compact_message_recommends_rich_and_warns_short(self) -> None:
        rich = evaluate_compact_message(
            "@1|D:g|A:rf|T:gt|F:rs|R:nb,nm|O:code",
            self.registry,
            prefer_tiktoken=False,
        )
        self.assertIsInstance(rich, TokenReport)
        self.assertTrue(rich.recommended)
        self.assertIn("RECOMENDADO", format_token_report(rich))

        short = evaluate_compact_message("@1|A:a", self.registry, prefer_tiktoken=False)
        self.assertFalse(short.recommended)
        self.assertIn("ALERTA", format_token_report(short))

        literal_short = evaluate_compact_message(
            '@1|A:"traduzir JSON"|T:"E-mail"',
            self.registry,
            prefer_tiktoken=False,
        )
        self.assertFalse(literal_short.recommended)

    def test_evaluate_ignores_payload_to_avoid_distortion(self) -> None:
        base_msg = '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'
        with_payload = f"{base_msg}\n---PAYLOAD---\n" + ("linha de texto muito longa " * 50)

        rep_plain = evaluate_compact_message(base_msg, self.registry, prefer_tiktoken=False)
        rep_payload = evaluate_compact_message(with_payload, self.registry, prefer_tiktoken=False)
        self.assertEqual(rep_plain.original_tokens, rep_payload.original_tokens)
        self.assertEqual(rep_plain.compact_tokens, rep_payload.compact_tokens)
        self.assertEqual(rep_plain.recommended, rep_payload.recommended)


if __name__ == "__main__":
    unittest.main()
