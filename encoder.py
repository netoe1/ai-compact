"""Codificador determinístico do protocolo @1 (modo sessão e modo autônomo)."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from protocol import (
    PAYLOAD_DELIMITER,
    CompactError,
    DictionaryRegistry,
    ProtocolSyntaxError,
    RequestMessage,
    ValueToken,
    load_dictionaries,
    parse_value_token,
    serialize_request,
    split_unquoted,
    validate_request,
)


def read_payload_file(path: Path | str) -> str:
    """Lê um arquivo de payload em UTF-8 preservando quebras de linha integralmente."""
    file_path = Path(path)
    if not file_path.is_file():
        raise CompactError(f"Arquivo de payload não encontrado: {file_path}")
    try:
        with file_path.open("r", encoding="utf-8", newline="") as fh:
            return fh.read()
    except OSError as exc:
        raise CompactError(f"Erro ao ler arquivo de payload '{file_path}': {exc}") from exc


def _coerce_token(raw: str | ValueToken | None, field_name: str) -> ValueToken | None:
    if raw is None:
        return None
    if isinstance(raw, ValueToken):
        return raw
    if not isinstance(raw, str):
        raise ProtocolSyntaxError(f"Valor inválido para o campo '{field_name}'.")
    return parse_value_token(raw)


def _coerce_token_list(
    raw: str | Iterable[str | ValueToken] | None,
    field_name: str,
) -> tuple[ValueToken, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        if not raw:
            return ()
        items: list[str | ValueToken] = list(split_unquoted(raw, ","))
    else:
        items = list(raw)

    tokens: list[ValueToken] = []
    seen: set[tuple[str, bool]] = set()
    for item in items:
        if isinstance(item, str) and not item:
            raise ProtocolSyntaxError(f"Item vazio na lista do campo '{field_name}'.")
        token = _coerce_token(item, field_name)
        assert token is not None
        key = (token.value, token.is_literal)
        if key in seen:
            raise ProtocolSyntaxError(f"Item duplicado '{token.value}' no campo '{field_name}'.")
        seen.add(key)
        tokens.append(token)
    return tuple(tokens)


def encode_standalone(
    msg: RequestMessage,
    registry: DictionaryRegistry | None = None,
) -> str:
    """Gera pacote autônomo P1;DICT[...];REQ[...] embutindo apenas códigos usados."""
    reg = registry or load_dictionaries()
    validate_request(msg, reg)

    header_msg = RequestMessage(
        action=msg.action,
        domain=msg.domain,
        target=msg.target,
        focuses=msg.focuses,
        restrictions=msg.restrictions,
        inputs=msg.inputs,
        output=msg.output,
        extra=msg.extra,
        payload=None,
        version=msg.version,
    )
    header = serialize_request(header_msg, reg)

    entries: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add_entry(code: str, meaning: str) -> None:
        pair = (code, meaning)
        if pair not in seen:
            seen.add(pair)
            entries.append(pair)

    if not msg.action.is_literal:
        add_entry(msg.action.value, reg.resolve_code("actions", msg.action.value, msg.domain))

    if msg.domain is not None and msg.target is not None and not msg.target.is_literal:
        add_entry(msg.target.value, reg.resolve_target(msg.target.value, msg.domain))

    for token in msg.focuses:
        if not token.is_literal:
            add_entry(token.value, reg.resolve_code("focuses", token.value, msg.domain))

    for token in msg.restrictions:
        if not token.is_literal:
            add_entry(token.value, reg.resolve_code("restrictions", token.value, msg.domain))

    if msg.output is not None and not msg.output.is_literal:
        add_entry(msg.output.value, reg.resolve_code("outputs", msg.output.value, msg.domain))

    if entries:
        dict_body = ";".join(f"{code}={meaning}" for code, meaning in entries)
        packaged = f"P1;DICT[{dict_body}];REQ[{header}]"
    else:
        packaged = f"P1;REQ[{header}]"

    if msg.payload is not None:
        return f"{packaged}\n{PAYLOAD_DELIMITER}\n{msg.payload}"
    return packaged


def encode_request(
    *,
    action: str | ValueToken,
    domain: str | None = None,
    target: str | ValueToken | None = None,
    focuses: str | Iterable[str | ValueToken] | None = None,
    restrictions: str | Iterable[str | ValueToken] | None = None,
    inputs: str | Iterable[str | ValueToken] | None = None,
    output: str | ValueToken | None = None,
    extra: str | ValueToken | None = None,
    payload: str | None = None,
    payload_file: Path | str | None = None,
    standalone: bool = False,
    registry: DictionaryRegistry | None = None,
) -> str:
    """Codifica uma instrução estruturada no protocolo @1 (sessão ou standalone)."""
    if payload is not None and payload_file is not None:
        raise CompactError("Informe apenas 'payload' ou 'payload_file', não ambos.")

    resolved_payload = read_payload_file(payload_file) if payload_file is not None else payload
    action_token = _coerce_token(action, "A")
    if action_token is None:
        raise ProtocolSyntaxError("Campo obrigatório 'A' (ação) ausente.")

    reg = registry or load_dictionaries()
    msg = RequestMessage(
        action=action_token,
        domain=domain,
        target=_coerce_token(target, "T"),
        focuses=_coerce_token_list(focuses, "F"),
        restrictions=_coerce_token_list(restrictions, "R"),
        inputs=_coerce_token_list(inputs, "I"),
        output=_coerce_token(output, "O"),
        extra=_coerce_token(extra, "X"),
        payload=resolved_payload,
    )

    if standalone:
        return encode_standalone(msg, reg)
    return serialize_request(msg, reg)
