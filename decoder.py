"""Decodificador determinístico de mensagens @1 para português legível."""

from __future__ import annotations

from protocol import (
    PAYLOAD_DELIMITER,
    DictionaryRegistry,
    RequestMessage,
    ResponseMessage,
    load_dictionaries,
    parse_message,
    validate_request,
    validate_response,
)

_STATUS_LABELS: dict[str, str] = {
    "ok": "Sucesso",
    "err": "Erro",
    "ask": "Dúvida/Confirmação",
}


def _capitalize_first(text: str) -> str:
    if not text:
        return text
    return text[0].upper() + text[1:]


def decode_request(
    msg: RequestMessage,
    registry: DictionaryRegistry | None = None,
) -> str:
    """Expande uma RequestMessage validada para português estruturado determinístico."""
    reg = registry or load_dictionaries()
    validate_request(msg, reg)

    prefix = f"[Domínio: {reg.get_domain(msg.domain).name}] " if msg.domain is not None else ""
    action_text = (
        msg.action.value
        if msg.action.is_literal
        else reg.resolve_code("actions", msg.action.value, msg.domain)
    )

    head = f"{prefix}{_capitalize_first(action_text)}"
    if msg.target is not None:
        if msg.target.is_literal or msg.domain is None:
            target_text = msg.target.value
        else:
            target_text = reg.resolve_target(msg.target.value, msg.domain)
        head = f"{head} {target_text}"

    segments: list[str] = [head]

    if msg.focuses:
        focus_items = [
            token.value if token.is_literal else reg.resolve_code("focuses", token.value, msg.domain)
            for token in msg.focuses
        ]
        segments.append(f"Foco: {', '.join(focus_items)}")

    if msg.restrictions:
        restriction_items = [
            token.value if token.is_literal else reg.resolve_code("restrictions", token.value, msg.domain)
            for token in msg.restrictions
        ]
        segments.append(f"Restrições: {', '.join(restriction_items)}")

    if msg.inputs:
        segments.append(f"Entrada: {', '.join(token.value for token in msg.inputs)}")

    if msg.output is not None:
        output_text = (
            msg.output.value
            if msg.output.is_literal
            else reg.resolve_code("outputs", msg.output.value, msg.domain)
        )
        segments.append(f"Saída: {output_text}")

    if msg.extra is not None:
        segments.append(f"Extra: {msg.extra.value}")

    expanded = " | ".join(segments) + "."
    if msg.payload is not None:
        return f"{expanded}\n{PAYLOAD_DELIMITER}\n{msg.payload}"
    return expanded


def decode_response(msg: ResponseMessage) -> str:
    """Expande uma ResponseMessage validada para português estruturado determinístico."""
    validate_response(msg)
    segments: list[str] = [f"Status: {_STATUS_LABELS[msg.status]}"]

    if msg.changes:
        segments.append(f"Itens: {', '.join(token.value for token in msg.changes)}")
    if msg.summary:
        segments.append(f"Resumo: {', '.join(token.value for token in msg.summary)}")
    if msg.warnings is not None:
        warning_text = "nenhum" if msg.warnings.value == "0" else msg.warnings.value
        segments.append(f"Alertas: {warning_text}")

    expanded = " | ".join(segments) + "."
    if msg.payload is not None:
        return f"{expanded}\n{PAYLOAD_DELIMITER}\n{msg.payload}"
    return expanded


def decode_message(
    raw_text: str,
    registry: DictionaryRegistry | None = None,
) -> str:
    """Valida, parseia e decodifica qualquer mensagem @1 (requisição ou resposta)."""
    reg = registry or load_dictionaries()
    parsed = parse_message(raw_text, reg)
    if isinstance(parsed, RequestMessage):
        return decode_request(parsed, reg)
    return decode_response(parsed)
