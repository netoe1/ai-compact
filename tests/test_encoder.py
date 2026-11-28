"""Testes de regressão automatizados para encoder.py (Fase 3)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from encoder import encode_request, read_payload_file
from protocol import (
    CompactError,
    ProtocolSyntaxError,
    UnknownCodeError,
    load_dictionaries,
)


class TestEncoder(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = load_dictionaries()

    def test_encode_general_purpose_request(self) -> None:
        result = encode_request(
            action="r",
            target='"Relatório trimestral"',
            focuses="cl,cn",
            restrictions="nf",
            output="list",
            registry=self.registry,
        )
        self.assertEqual(result, '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list')

    def test_encode_with_pluggable_domain(self) -> None:
        result = encode_request(
            domain="g",
            action="rf",
            target="gt",
            focuses="rs",
            restrictions="nb,nm",
            output="code",
            registry=self.registry,
        )
        self.assertEqual(result, "@1|D:g|A:rf|T:gt|F:rs|R:nb,nm|O:code")

    def test_encode_standalone_embeds_only_used_dictionary_codes(self) -> None:
        result = encode_request(
            action="r",
            target='"Relatório Q4"',
            focuses="cl",
            restrictions="nf",
            output="list",
            standalone=True,
            registry=self.registry,
        )
        expected = (
            "P1;DICT[r=resumir;cl=clareza;nf=não inventar fatos;list=retornar em lista de tópicos];"
            'REQ[@1|A:r|T:"Relatório Q4"|F:cl|R:nf|O:list]'
        )
        self.assertEqual(result, expected)

    def test_encode_standalone_all_literals_omits_dict(self) -> None:
        result = encode_request(
            action='"traduzir para inglês"',
            target='"E-mail do cliente"',
            restrictions='"manter tom cordial"',
            standalone=True,
            registry=self.registry,
        )
        self.assertEqual(
            result,
            'P1;REQ[@1|A:"traduzir para inglês"|T:"E-mail do cliente"|R:"manter tom cordial"]',
        )

    def test_encode_with_payload_file_preserves_exact_content(self) -> None:
        content = "linha 1 | com pipe\r\n  indentado  \r\n---PAYLOAD---\r\nfinal"
        with tempfile.TemporaryDirectory() as tmp:
            payload_path = Path(tmp) / "doc.txt"
            with payload_path.open("w", encoding="utf-8", newline="") as fh:
                fh.write(content)

            self.assertEqual(read_payload_file(payload_path), content)
            encoded = encode_request(
                action="a",
                target='"Contrato 2026"',
                payload_file=payload_path,
                registry=self.registry,
            )
            self.assertEqual(encoded, f'@1|A:a|T:"Contrato 2026"\n---PAYLOAD---\n{content}')

    def test_encode_errors_on_unknown_code_duplicate_or_missing_file(self) -> None:
        with self.assertRaises(UnknownCodeError):
            encode_request(action="nao_existe", registry=self.registry)

        with self.assertRaises(ProtocolSyntaxError):
            encode_request(action="r", focuses="cl,cl", registry=self.registry)

        with self.assertRaises(CompactError):
            encode_request(action="r", payload_file="/caminho/inexistente/arquivo.txt", registry=self.registry)

        with self.assertRaises(CompactError):
            encode_request(action="r", payload="abc", payload_file="x.txt", registry=self.registry)


if __name__ == "__main__":
    unittest.main()
