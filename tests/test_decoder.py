"""Testes de regressão automatizados para decoder.py e round-trip (Fase 3)."""

from __future__ import annotations

import unittest

from decoder import decode_message
from encoder import encode_request
from protocol import CanonicalOrderError, UnknownCodeError, load_dictionaries


class TestDecoder(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = load_dictionaries()

    def test_decode_general_purpose_readme_example(self) -> None:
        raw = '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'
        expected = (
            "Resumir Relatório trimestral | Foco: clareza, concisão | "
            "Restrições: não inventar fatos | Saída: retornar em lista de tópicos."
        )
        self.assertEqual(decode_message(raw, self.registry), expected)

    def test_decode_domain_readme_example(self) -> None:
        raw = "@1|D:g|A:rf|T:gt|F:rs|R:nb,nm|O:code"
        expected = (
            "[Domínio: Governança] Refatorar Gantt | Foco: responsividade | "
            "Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código."
        )
        self.assertEqual(decode_message(raw, self.registry), expected)

    def test_decode_minimal_and_literal_requests(self) -> None:
        self.assertEqual(decode_message("@1|A:a", self.registry), "Analisar.")
        self.assertEqual(
            decode_message('@1|A:"traduzir JSON"|T:"E-mail, urgente"|I:msg.txt|X:pt-BR', self.registry),
            "Traduzir JSON E-mail, urgente | Entrada: msg.txt | Extra: pt-BR.",
        )

    def test_decode_responses(self) -> None:
        self.assertEqual(
            decode_message("@1|S:ok|C:3|M:resumo,riscos,acoes|W:0", self.registry),
            "Status: Sucesso | Itens: 3 | Resumo: resumo, riscos, acoes | Alertas: nenhum.",
        )
        self.assertEqual(
            decode_message("@1|S:err|W:timeout", self.registry),
            "Status: Erro | Alertas: timeout.",
        )
        self.assertEqual(
            decode_message("@1|S:ask|M:confirmar_escopo", self.registry),
            "Status: Dúvida/Confirmação | Resumo: confirmar_escopo.",
        )

    def test_decode_preserves_payload_intact(self) -> None:
        payload = "col1,col2\n1 | 2,3\n  fim  "
        raw = f"@1|A:ex|O:json\n---PAYLOAD---\n{payload}"
        expected = f"Extrair | Saída: retornar em JSON.\n---PAYLOAD---\n{payload}"
        self.assertEqual(decode_message(raw, self.registry), expected)

    def test_round_trip_encode_then_decode(self) -> None:
        encoded = encode_request(
            action="cp",
            target='"Proposta A vs B"',
            focuses='pr,"custo-benefício"',
            restrictions="nf,st",
            output="tbl",
            registry=self.registry,
        )
        decoded = decode_message(encoded, self.registry)
        self.assertEqual(
            decoded,
            "Comparar Proposta A vs B | Foco: precisão, custo-benefício | "
            "Restrições: não inventar fatos, manter tom formal | Saída: retornar em tabela.",
        )

    def test_decode_rejects_invalid_messages_fail_fast(self) -> None:
        with self.assertRaises(CanonicalOrderError):
            decode_message("@1|O:list|A:r", self.registry)
        with self.assertRaises(UnknownCodeError):
            decode_message("@1|A:desconhecido", self.registry)


if __name__ == "__main__":
    unittest.main()
