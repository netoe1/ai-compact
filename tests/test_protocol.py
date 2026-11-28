"""Testes de regressão automatizados para protocol.py (Fase 2)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from protocol import (
    CanonicalOrderError,
    DictionaryError,
    ProtocolSyntaxError,
    RequestMessage,
    ResponseMessage,
    UnknownCodeError,
    ValueToken,
    load_dictionaries,
    parse_message,
    serialize_request,
    serialize_response,
    split_payload,
    split_unquoted,
    validate_message,
)


class TestProtocol(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = load_dictionaries()

    def test_parse_and_serialize_general_purpose_request_round_trip(self) -> None:
        raw = '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'
        msg = parse_message(raw, self.registry)
        self.assertIsInstance(msg, RequestMessage)
        assert isinstance(msg, RequestMessage)
        self.assertIsNone(msg.domain)
        self.assertEqual(msg.action, ValueToken("r", is_literal=False))
        self.assertEqual(msg.target, ValueToken("Relatório trimestral", is_literal=True))
        self.assertEqual(msg.focuses, (ValueToken("cl"), ValueToken("cn")))
        self.assertEqual(msg.restrictions, (ValueToken("nf"),))
        self.assertEqual(msg.output, ValueToken("list"))
        self.assertEqual(serialize_request(msg, self.registry), raw)

    def test_parse_and_serialize_with_pluggable_domain_and_extensions(self) -> None:
        raw = "@1|D:g|A:rf|T:gt|F:rs,pf|R:nb,nm|I:Gantt.tsx|O:code|X:v2"
        msg = parse_message(raw, self.registry)
        self.assertIsInstance(msg, RequestMessage)
        assert isinstance(msg, RequestMessage)
        self.assertEqual(msg.domain, "g")
        self.assertEqual(msg.action, ValueToken("rf"))
        self.assertEqual(msg.target, ValueToken("gt"))
        self.assertEqual(serialize_request(msg, self.registry), raw)

    def test_parse_quoted_literals_with_pipes_commas_and_escapes(self) -> None:
        raw = '@1|A:"traduzir | adaptar"|T:"Contrato \\"2026\\", anexo A"|F:cl,"tom, formal"|R:"não remover \\\\ barras"|O:"texto corrido"'
        msg = parse_message(raw, self.registry)
        assert isinstance(msg, RequestMessage)
        self.assertEqual(msg.action, ValueToken("traduzir | adaptar", is_literal=True))
        self.assertEqual(msg.target, ValueToken('Contrato "2026", anexo A', is_literal=True))
        self.assertEqual(msg.focuses, (ValueToken("cl"), ValueToken("tom, formal", is_literal=True)))
        self.assertEqual(msg.restrictions, (ValueToken("não remover \\ barras", is_literal=True),))
        self.assertEqual(msg.output, ValueToken("texto corrido", is_literal=True))
        self.assertEqual(serialize_request(msg, self.registry), raw)

    def test_free_target_without_domain_and_quoted_target_with_domain(self) -> None:
        msg1 = parse_message("@1|A:a|T:planilha_vendas", self.registry)
        assert isinstance(msg1, RequestMessage)
        self.assertEqual(msg1.target, ValueToken("planilha_vendas", is_literal=False))

        msg2 = parse_message('@1|D:g|A:a|T:"Novo módulo ad-hoc"', self.registry)
        assert isinstance(msg2, RequestMessage)
        self.assertEqual(msg2.target, ValueToken("Novo módulo ad-hoc", is_literal=True))

    def test_response_parse_and_serialize_round_trip(self) -> None:
        for status in ("ok", "err", "ask"):
            raw = f"@1|S:{status}|C:item1,item2|M:resumo,detalhe|W:0"
            res = parse_message(raw, self.registry)
            self.assertIsInstance(res, ResponseMessage)
            assert isinstance(res, ResponseMessage)
            self.assertEqual(res.status, status)
            self.assertEqual(serialize_response(res), raw)

    def test_payload_isolation_byte_for_byte(self) -> None:
        payload = (
            "  linha com indentação  \n"
            "valor | com | pipes\n"
            "---PAYLOAD---\n"
            '{"chave": "valor"}\n\n'
        )
        raw = f"@1|A:a|O:json\n---PAYLOAD---\n{payload}"
        msg = parse_message(raw, self.registry)
        assert isinstance(msg, RequestMessage)
        self.assertEqual(msg.payload, payload)
        self.assertEqual(serialize_request(msg, self.registry), raw)

    def test_payload_preserves_crlf_and_empty_payload(self) -> None:
        header, payload = split_payload("@1|A:r\r\n---PAYLOAD---\r\nlinha1\r\nlinha2  ")
        self.assertEqual(header, "@1|A:r")
        self.assertEqual(payload, "linha1\r\nlinha2  ")

        header2, payload2 = split_payload("@1|A:r\n---PAYLOAD---\n")
        self.assertEqual(header2, "@1|A:r")
        self.assertEqual(payload2, "")

    def test_reject_invalid_canonical_order(self) -> None:
        with self.assertRaises(CanonicalOrderError):
            validate_message("@1|T:gt|A:r", self.registry)
        with self.assertRaises(CanonicalOrderError):
            validate_message("@1|A:r|D:g", self.registry)
        with self.assertRaises(CanonicalOrderError):
            validate_message("@1|M:resumo|S:ok", self.registry)

    def test_reject_syntax_errors(self) -> None:
        invalid_messages = [
            "",
            "@2|A:r",
            "@1",
            "@1|D:g|T:gt",  # falta A
            "@1|C:1|M:ok",  # falta S
            "@1|A:r|S:ok",  # mistura req e res
            "@1|A:r|Z:foo",  # chave desconhecida
            "@1|A:r|A:c",  # chave duplicada
            "@1|A:r|F:cl,,cn",  # item vazio em lista
            "@1|A:r|F:cl,cl",  # duplicado em lista
            '@1|A:"sem fechar',  # aspas não fechadas
            '@1|A:""',  # literal vazio
            '@1|D:"g"|A:r',  # domínio não pode ser literal
            "@1|D:g+fe|A:r",  # múltiplos domínios não suportados na v0.1
            '@1|S:"ok"',  # status não pode ser literal
            "@1|A:r\nlinha_extra_sem_delimitador",
        ]
        for raw in invalid_messages:
            with self.subTest(raw=raw):
                with self.assertRaises(ProtocolSyntaxError):
                    validate_message(raw, self.registry)

    def test_fail_fast_on_unknown_codes(self) -> None:
        unknown_cases = [
            "@1|A:zzz",
            "@1|A:r|F:inexistente",
            "@1|A:r|R:inexistente",
            "@1|A:r|O:inexistente",
            "@1|D:naoexiste|A:r",
            "@1|D:g|A:r|T:alvo_inexistente",
            "@1|S:maybe",
        ]
        for raw in unknown_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(UnknownCodeError):
                    validate_message(raw, self.registry)

    def test_dynamic_pluggable_domain_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            base_src = Path(__file__).resolve().parent.parent / "dictionaries" / "base.json"
            (tmp_dir / "base.json").write_text(base_src.read_text(encoding="utf-8"), encoding="utf-8")
            (tmp_dir / "juridico.json").write_text(
                json.dumps(
                    {
                        "code": "jur",
                        "name": "Jurídico",
                        "targets": {"ctr": "Contrato"},
                        "actions": {"rev": "revisar cláusulas"},
                        "focuses": {"lg": "LGPD"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            reg = load_dictionaries(tmp_dir)
            msg = parse_message("@1|D:jur|A:rev|T:ctr|F:lg,cl|O:list", reg)
            assert isinstance(msg, RequestMessage)
            self.assertEqual(reg.resolve_code("actions", "rev", "jur"), "revisar cláusulas")
            self.assertEqual(reg.resolve_target("ctr", "jur"), "Contrato")

    def test_duplicate_domain_code_raises_dictionary_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            base_src = Path(__file__).resolve().parent.parent / "dictionaries" / "base.json"
            (tmp_dir / "base.json").write_text(base_src.read_text(encoding="utf-8"), encoding="utf-8")
            for fname in ("a.json", "b.json"):
                (tmp_dir / fname).write_text(
                    json.dumps({"code": "dup", "name": "Duplicado", "targets": {"x": "X"}}),
                    encoding="utf-8",
                )
            with self.assertRaises(DictionaryError):
                load_dictionaries(tmp_dir)

    def test_split_unquoted_raises_on_unclosed_quote(self) -> None:
        with self.assertRaises(ProtocolSyntaxError):
            split_unquoted('a|"b|c', "|")


if __name__ == "__main__":
    unittest.main()
