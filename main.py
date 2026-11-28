"""Interface de linha de comando (CLI) do ai-compact."""

from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path
from typing import TextIO

from decoder import decode_message
from encoder import encode_request
from protocol import (
    CompactError,
    DictionaryRegistry,
    RequestMessage,
    load_dictionaries,
    validate_message,
)
from tokenizer import evaluate_compact_message, format_token_report

ROOT_DIR = Path(__file__).resolve().parent
BOOTSTRAP_TEMPLATE_PATH = ROOT_DIR / "prompts" / "bootstrap.txt"


def render_bootstrap(
    domain_code: str | None = None,
    *,
    template_path: Path = BOOTSTRAP_TEMPLATE_PATH,
    registry: DictionaryRegistry | None = None,
) -> str:
    """Renderiza o prompt de bootstrap com o dicionário base e domínio opcional."""
    if not template_path.is_file():
        raise CompactError(f"Template de bootstrap não encontrado: {template_path}")

    reg = registry or load_dictionaries()
    template = template_path.read_text(encoding="utf-8")

    base_lines = [
        f"- Ações (A): {', '.join(f'{k}={v}' for k, v in reg.actions.items())}",
        f"- Focos (F): {', '.join(f'{k}={v}' for k, v in reg.focuses.items())}",
        f"- Restrições (R): {', '.join(f'{k}={v}' for k, v in reg.restrictions.items())}",
        f"- Saídas (O): {', '.join(f'{k}={v}' for k, v in reg.outputs.items())}",
    ]

    domain_section = ""
    if domain_code is not None:
        domain = reg.get_domain(domain_code)
        domain_lines = [
            f"## Domínio Ativo: {domain.name} (D:{domain.code})",
            f"- Alvos (T): {', '.join(f'{k}={v}' for k, v in domain.targets.items())}",
        ]
        for label, mapping in (
            ("Ações extras (A)", domain.actions),
            ("Focos extras (F)", domain.focuses),
            ("Restrições extras (R)", domain.restrictions),
            ("Saídas extras (O)", domain.outputs),
        ):
            if mapping:
                domain_lines.append(f"- {label}: {', '.join(f'{k}={v}' for k, v in mapping.items())}")
        domain_section = "\n".join(domain_lines)

    rendered = (
        template.replace("{{BASE_DICTIONARY}}", "\n".join(base_lines))
        .replace("{{DOMAIN_SECTION}}", domain_section)
        .strip()
    )
    return rendered


def _read_message_input(message_arg: str | None, stdin_stream: TextIO) -> str:
    if message_arg is not None and message_arg != "-":
        return message_arg
    if hasattr(stdin_stream, "isatty") and stdin_stream.isatty():
        raise CompactError("Informe a mensagem @1 como argumento ou via entrada padrão (stdin).")
    content = stdin_stream.read()
    if not content:
        raise CompactError("Nenhuma mensagem @1 recebida na entrada padrão (stdin).")
    return content


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-compact",
        description="CLI local e offline para codificação e decodificação determinística do protocolo @1.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # encode
    enc = subparsers.add_parser("encode", help="Codificar uma instrução estruturada no protocolo @1.")
    enc.add_argument("-d", "--domain", help="Código do domínio plugável (ex.: g).")
    enc.add_argument("-a", "--action", required=True, help="Ação principal (código ou \"literal\").")
    enc.add_argument("-t", "--target", help="Alvo ou assunto (código, livre ou \"literal\").")
    enc.add_argument("-f", "--focuses", help="Focos separados por vírgula (ex.: cl,cn).")
    enc.add_argument("-r", "--restrictions", help="Restrições separadas por vírgula (ex.: nf,st).")
    enc.add_argument("-i", "--inputs", help="Entradas/referências separadas por vírgula.")
    enc.add_argument("-o", "--output", help="Formato esperado da saída (ex.: list, json, code).")
    enc.add_argument("-x", "--extra", help="Metadado adicional curto.")
    enc.add_argument("--payload-file", help="Arquivo cujo conteúdo será anexado em ---PAYLOAD---.")
    enc.add_argument(
        "--standalone",
        action="store_true",
        help="Gerar pacote autônomo P1;DICT[...];REQ[...] com apenas os códigos usados.",
    )

    # decode
    dec = subparsers.add_parser("decode", help="Decodificar uma mensagem @1 para português legível.")
    dec.add_argument("message", nargs="?", help="Mensagem @1 (ou '-' / stdin).")

    # validate
    val = subparsers.add_parser("validate", help="Validar sintaxe, ordem canônica e códigos de uma mensagem @1.")
    val.add_argument("message", nargs="?", help="Mensagem @1 (ou '-' / stdin).")

    # tokens
    tok = subparsers.add_parser("tokens", help="Comparar custo em tokens e verificar se a compactação compensa.")
    tok.add_argument("message", nargs="?", help="Mensagem @1 (ou '-' / stdin).")

    # bootstrap
    boot = subparsers.add_parser("bootstrap", help="Exibir o prompt de inicialização de sessão para LLMs.")
    boot.add_argument("--domain", help="Código de domínio opcional para incluir no bootstrap.")

    # test
    subparsers.add_parser("test", help="Executar a suíte de testes de regressão automatizados.")

    return parser


def main(
    argv: list[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    in_stream = stdin if stdin is not None else sys.stdin
    out_stream = stdout if stdout is not None else sys.stdout
    err_stream = stderr if stderr is not None else sys.stderr

    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return int(code) if isinstance(code, int) else 2

    try:
        if args.command == "encode":
            result = encode_request(
                domain=args.domain,
                action=args.action,
                target=args.target,
                focuses=args.focuses,
                restrictions=args.restrictions,
                inputs=args.inputs,
                output=args.output,
                extra=args.extra,
                payload_file=args.payload_file,
                standalone=args.standalone,
            )
            print(result, file=out_stream)
            return 0

        if args.command == "decode":
            raw = _read_message_input(args.message, in_stream)
            print(decode_message(raw), file=out_stream)
            return 0

        if args.command == "validate":
            raw = _read_message_input(args.message, in_stream)
            parsed = validate_message(raw)
            kind = "requisição" if isinstance(parsed, RequestMessage) else "resposta"
            print(f"OK: mensagem @1 válida ({kind}).", file=out_stream)
            return 0

        if args.command == "tokens":
            raw = _read_message_input(args.message, in_stream)
            report = evaluate_compact_message(raw)
            print(format_token_report(report), file=out_stream)
            return 0

        if args.command == "bootstrap":
            print(render_bootstrap(args.domain), file=out_stream)
            return 0

        if args.command == "test":
            suite = unittest.defaultTestLoader.discover(
                start_dir=str(ROOT_DIR / "tests"),
            )
            runner = unittest.TextTestRunner(stream=out_stream, verbosity=2)
            test_result = runner.run(suite)
            return 0 if test_result.wasSuccessful() else 1

    except CompactError as exc:
        print(f"Erro: {exc}", file=err_stream)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
