"""Testes de regressão automatizados para os dicionários e template de bootstrap (Fase 1)."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DICTIONARIES_DIR = ROOT_DIR / "dictionaries"
BOOTSTRAP_PATH = ROOT_DIR / "prompts" / "bootstrap.txt"
CODE_PATTERN = re.compile(r"^[a-z0-9_-]+$")


class TestPhase1DictionariesAndBootstrap(unittest.TestCase):
    def test_base_dictionary_structure_and_counts(self) -> None:
        base_path = DICTIONARIES_DIR / "base.json"
        self.assertTrue(base_path.is_file(), "dictionaries/base.json deve existir")

        data = json.loads(base_path.read_text(encoding="utf-8"))
        self.assertEqual(data.get("version"), "1")
        self.assertEqual(len(data["actions"]), 12)
        self.assertEqual(len(data["focuses"]), 9)
        self.assertEqual(len(data["restrictions"]), 6)
        self.assertEqual(len(data["outputs"]), 8)

        for category in ("actions", "focuses", "restrictions", "outputs"):
            entries = data[category]
            self.assertIsInstance(entries, dict)
            for code, meaning in entries.items():
                self.assertRegex(code, CODE_PATTERN, f"Código inválido em base.{category}: {code}")
                self.assertIsInstance(meaning, str)
                self.assertTrue(meaning.strip(), f"Significado vazio em base.{category}.{code}")

    def test_governanca_dictionary_structure_and_no_unintended_collisions(self) -> None:
        base_data = json.loads((DICTIONARIES_DIR / "base.json").read_text(encoding="utf-8"))
        gov_path = DICTIONARIES_DIR / "governanca.json"
        self.assertTrue(gov_path.is_file(), "dictionaries/governanca.json deve existir")

        gov_data = json.loads(gov_path.read_text(encoding="utf-8"))
        self.assertEqual(gov_data.get("code"), "g")
        self.assertEqual(gov_data.get("name"), "Governança")
        self.assertEqual(len(gov_data["targets"]), 12)

        for category in ("targets", "actions", "focuses", "restrictions", "outputs"):
            entries = gov_data[category]
            self.assertIsInstance(entries, dict)
            for code, meaning in entries.items():
                self.assertRegex(code, CODE_PATTERN, f"Código inválido em governanca.{category}: {code}")
                self.assertIsInstance(meaning, str)
                self.assertTrue(meaning.strip(), f"Significado vazio em governanca.{category}.{code}")

        for category in ("actions", "focuses", "restrictions", "outputs"):
            overlap = set(gov_data[category]).intersection(base_data[category])
            self.assertEqual(overlap, set(), f"Colisão inesperada com base.json em {category}: {overlap}")

    def test_bootstrap_template_placeholders_and_rules(self) -> None:
        self.assertTrue(BOOTSTRAP_PATH.is_file(), "prompts/bootstrap.txt deve existir")
        content = BOOTSTRAP_PATH.read_text(encoding="utf-8")

        self.assertIn("@1|D:<dominio>|A:<acao>|T:<alvo>|F:<foco>|R:<restricoes>|I:<entrada>|O:<saida>|X:<extra>", content)
        self.assertIn("@1|S:<status>|C:<itens>|M:<resumo>|W:<alertas>", content)
        self.assertIn("---PAYLOAD---", content)
        self.assertIn('`"...\"`'.replace('\\"', '"'), content)
        self.assertIn("{{BASE_DICTIONARY}}", content)
        self.assertIn("{{DOMAIN_SECTION}}", content)

        rendered_without_domain = (
            content.replace("{{BASE_DICTIONARY}}", "A: r=resumir")
            .replace("{{DOMAIN_SECTION}}", "")
            .strip()
        )
        self.assertNotIn("{{", rendered_without_domain)
        self.assertNotIn("}}", rendered_without_domain)


if __name__ == "__main__":
    unittest.main()
