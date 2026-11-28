"""Testes de regressão automatizados para a interface CLI em main.py (Fase 5)."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from main import main


class TestCLI(unittest.TestCase):
    def _run(self, argv: list[str], stdin_text: str = "") -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        inp = io.StringIO(stdin_text)
        code = main(argv, stdin=inp, stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_encode_general_and_standalone_and_payload_file(self) -> None:
        code, out, err = self._run(
            ["encode", "-a", "r", "-t", '"Relatório trimestral"', "-f", "cl,cn", "-r", "nf", "-o", "list"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out.strip(), '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list')

        code_s, out_s, err_s = self._run(
            ["encode", "-a", "r", "-t", '"Relatório Q4"', "-f", "cl", "-r", "nf", "-o", "list", "--standalone"]
        )
        self.assertEqual(code_s, 0)
        self.assertEqual(err_s, "")
        self.assertIn("P1;DICT[", out_s)
        self.assertIn("];REQ[@1|A:r|", out_s)

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "doc.txt"
            p.write_text("texto | original\nlinha 2", encoding="utf-8")
            code_p, out_p, err_p = self._run(
                ["encode", "-a", "a", "-t", '"Doc"', "--payload-file", str(p)]
            )
            self.assertEqual(code_p, 0)
            self.assertEqual(err_p, "")
            self.assertEqual(out_p, '@1|A:a|T:"Doc"\n---PAYLOAD---\ntexto | original\nlinha 2\n')

    def test_decode_validate_and_tokens_via_arg_and_stdin(self) -> None:
        msg = '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'

        code_d, out_d, err_d = self._run(["decode", msg])
        self.assertEqual(code_d, 0)
        self.assertEqual(err_d, "")
        self.assertEqual(
            out_d.strip(),
            "Resumir Relatório trimestral | Foco: clareza, concisão | "
            "Restrições: não inventar fatos | Saída: retornar em lista de tópicos.",
        )

        # Via stdin com payload
        code_in, out_in, err_in = self._run(["decode", "-"], stdin_text=f"{msg}\n---PAYLOAD---\ndados")
        self.assertEqual(code_in, 0)
        self.assertEqual(err_in, "")
        self.assertIn("---PAYLOAD---\ndados", out_in)

        code_v, out_v, err_v = self._run(["validate", msg])
        self.assertEqual(code_v, 0)
        self.assertEqual(err_v, "")
        self.assertIn("OK:", out_v)

        code_t, out_t, err_t = self._run(["tokens", msg])
        self.assertEqual(code_t, 0)
        self.assertEqual(err_t, "")
        self.assertIn("Tokens originais", out_t)
        self.assertIn("Veredito", out_t)

    def test_bootstrap_general_domain_and_unknown_domain(self) -> None:
        code, out, err = self._run(["bootstrap"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertNotIn("{{", out)
        self.assertNotIn("Governança", out)

        code_g, out_g, err_g = self._run(["bootstrap", "--domain", "g"])
        self.assertEqual(code_g, 0)
        self.assertEqual(err_g, "")
        self.assertIn("Governança", out_g)
        self.assertIn("gt=Gantt", out_g)

        code_bad, out_bad, err_bad = self._run(["bootstrap", "--domain", "inexistente"])
        self.assertEqual(code_bad, 1)
        self.assertEqual(out_bad, "")
        self.assertIn("Erro:", err_bad)

    def test_error_exit_codes_and_stderr_separation(self) -> None:
        # Erro de protocolo -> exit code 1 e stderr preenchido
        code1, out1, err1 = self._run(["validate", "@1|O:list|A:r"])
        self.assertEqual(code1, 1)
        self.assertEqual(out1, "")
        self.assertIn("Erro:", err1)

        # Erro de argumento CLI -> exit code 2
        with patch("sys.stderr", new_callable=io.StringIO):
            code2, out2, _ = self._run(["comando_invalido"])
            self.assertEqual(code2, 2)
            self.assertEqual(out2, "")

    def test_test_subcommand_returns_zero_on_success_and_one_on_failure(self) -> None:
        fake_ok = MagicMock(wasSuccessful=MagicMock(return_value=True))
        fake_fail = MagicMock(wasSuccessful=MagicMock(return_value=False))

        with patch("main.unittest.defaultTestLoader.discover", return_value=unittest.TestSuite()):
            with patch("main.unittest.TextTestRunner.run", return_value=fake_ok):
                code, _, err = self._run(["test"])
                self.assertEqual(code, 0)
                self.assertEqual(err, "")

            with patch("main.unittest.TextTestRunner.run", return_value=fake_fail):
                code_f, _, _ = self._run(["test"])
                self.assertEqual(code_f, 1)


if __name__ == "__main__":
    unittest.main()
