"""Núcleo da gramática geral, parser, validador, serializador e loader de dicionários (@1)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

PROTOCOL_VERSION = "@1"
PAYLOAD_DELIMITER = "---PAYLOAD---"

REQUEST_ORDER: tuple[str, ...] = ("D", "A", "T", "F", "R", "I", "O", "X")
RESPONSE_ORDER: tuple[str, ...] = ("S", "C", "M", "W")
VALID_STATUSES: tuple[str, ...] = ("ok", "err", "ask")

_REQUEST_KEYS = frozenset(REQUEST_ORDER)
_RESPONSE_KEYS = frozenset(RESPONSE_ORDER)
_REQUEST_INDEX = {key: idx for idx, key in enumerate(REQUEST_ORDER)}
_RESPONSE_INDEX = {key: idx for idx, key in enumerate(RESPONSE_ORDER)}
_CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
_DICTIONARY_CATEGORIES = ("actions", "focuses", "restrictions", "outputs")

DEFAULT_DICTIONARIES_DIR = Path(__file__).resolve().parent / "dictionaries"


class CompactError(Exception):
    """Erro base do protocolo ai-compact."""


class ProtocolSyntaxError(CompactError):
    """Sintaxe inválida, versão incorreta, aspas malformadas ou campo inválido."""


class CanonicalOrderError(CompactError):
    """Campos fora da ordem canônica do protocolo @1."""


class UnknownCodeError(CompactError):
    """Código de dicionário, domínio, alvo ou status desconhecido."""


class DictionaryError(CompactError):
    """Erro ao carregar ou validar arquivos de dicionário JSON."""


@dataclass(frozen=True)
class ValueToken:
    """Representa um valor semântico ou livre (código ou literal entre aspas)."""

    value: str
    is_literal: bool = False


@dataclass(frozen=True)
class DomainDictionary:
    """Vocabulário plugável de um domínio específico."""

    code: str
    name: str
    targets: dict[str, str] = field(default_factory=dict)
    actions: dict[str, str] = field(default_factory=dict)
    focuses: dict[str, str] = field(default_factory=dict)
    restrictions: dict[str, str] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)

    def get_category(self, category: str) -> dict[str, str]:
        mapping = {
            "targets": self.targets,
            "actions": self.actions,
            "focuses": self.focuses,
            "restrictions": self.restrictions,
            "outputs": self.outputs,
        }
        if category not in mapping:
            raise DictionaryError(f"Categoria de dicionário inválida: {category}")
        return mapping[category]


@dataclass(frozen=True)
class DictionaryRegistry:
    """Registro carregado contendo o dicionário base universal e domínios plugáveis."""

    version: str
    actions: dict[str, str]
    focuses: dict[str, str]
    restrictions: dict[str, str]
    outputs: dict[str, str]
    domains: dict[str, DomainDictionary] = field(default_factory=dict)

    def get_domain(self, domain_code: str) -> DomainDictionary:
        if domain_code not in self.domains:
            raise UnknownCodeError(f"Domínio desconhecido: '{domain_code}'.")
        return self.domains[domain_code]

    def resolve_code(self, category: str, code: str, domain_code: str | None = None) -> str:
        if category not in _DICTIONARY_CATEGORIES:
            raise DictionaryError(f"Categoria de dicionário inválida: {category}")

        if domain_code is not None:
            domain = self.get_domain(domain_code)
            domain_map = domain.get_category(category)
            if code in domain_map:
                return domain_map[code]

        base_map = getattr(self, category)
        if code in base_map:
            return base_map[code]

        context = f" (domínio '{domain_code}')" if domain_code else ""
        raise UnknownCodeError(f"Código desconhecido em '{category}'{context}: '{code}'.")

    def resolve_target(self, code: str, domain_code: str) -> str:
        domain = self.get_domain(domain_code)
        if code in domain.targets:
            return domain.targets[code]
        raise UnknownCodeError(f"Alvo desconhecido no domínio '{domain_code}': '{code}'.")


@dataclass(frozen=True)
class RequestMessage:
    """Mensagem de requisição estruturada no protocolo @1."""

    action: ValueToken
    domain: str | None = None
    target: ValueToken | None = None
    focuses: tuple[ValueToken, ...] = ()
    restrictions: tuple[ValueToken, ...] = ()
    inputs: tuple[ValueToken, ...] = ()
    output: ValueToken | None = None
    extra: ValueToken | None = None
    payload: str | None = None
    version: str = PROTOCOL_VERSION


@dataclass(frozen=True)
class ResponseMessage:
    """Mensagem de resposta estruturada no protocolo @1."""

    status: str
    changes: tuple[ValueToken, ...] = ()
    summary: tuple[ValueToken, ...] = ()
    warnings: ValueToken | None = None
    payload: str | None = None
    version: str = PROTOCOL_VERSION


def _validate_string_map(raw_map: object, label: str, source: Path) -> dict[str, str]:
    if not isinstance(raw_map, dict):
        raise DictionaryError(f"'{label}' deve ser um objeto JSON em {source.name}.")
    result: dict[str, str] = {}
    for code, meaning in raw_map.items():
        if not isinstance(code, str) or not _CODE_PATTERN.match(code):
            raise DictionaryError(f"Código inválido '{code}' em '{label}' ({source.name}).")
        if not isinstance(meaning, str) or not meaning.strip():
            raise DictionaryError(f"Significado inválido para '{code}' em '{label}' ({source.name}).")
        result[code] = meaning
    return result


def load_dictionaries(dictionaries_dir: Path | None = None) -> DictionaryRegistry:
    """Carrega base.json e descobre automaticamente todos os domínios *.json."""
    target_dir = dictionaries_dir or DEFAULT_DICTIONARIES_DIR
    if not target_dir.is_dir():
        raise DictionaryError(f"Diretório de dicionários não encontrado: {target_dir}")

    base_path = target_dir / "base.json"
    if not base_path.is_file():
        raise DictionaryError(f"Dicionário base obrigatório não encontrado: {base_path}")

    try:
        base_raw = json.loads(base_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DictionaryError(f"Falha ao ler {base_path.name}: {exc}") from exc

    if not isinstance(base_raw, dict):
        raise DictionaryError("base.json deve conter um objeto JSON na raiz.")

    version = base_raw.get("version")
    if not isinstance(version, str) or not version.strip():
        raise DictionaryError("Campo 'version' obrigatório ausente ou inválido em base.json.")

    actions = _validate_string_map(base_raw.get("actions"), "actions", base_path)
    focuses = _validate_string_map(base_raw.get("focuses"), "focuses", base_path)
    restrictions = _validate_string_map(base_raw.get("restrictions"), "restrictions", base_path)
    outputs = _validate_string_map(base_raw.get("outputs"), "outputs", base_path)

    domains: dict[str, DomainDictionary] = {}
    for json_path in sorted(target_dir.glob("*.json")):
        if json_path.name == "base.json":
            continue
        try:
            dom_raw = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DictionaryError(f"Falha ao ler {json_path.name}: {exc}") from exc

        if not isinstance(dom_raw, dict):
            raise DictionaryError(f"{json_path.name} deve conter um objeto JSON na raiz.")

        code = dom_raw.get("code")
        name = dom_raw.get("name")
        if not isinstance(code, str) or not _CODE_PATTERN.match(code):
            raise DictionaryError(f"Campo 'code' ausente ou inválido em {json_path.name}.")
        if not isinstance(name, str) or not name.strip():
            raise DictionaryError(f"Campo 'name' ausente ou inválido em {json_path.name}.")
        if code in domains:
            raise DictionaryError(f"Código de domínio duplicado '{code}' em {json_path.name}.")

        targets = _validate_string_map(dom_raw.get("targets"), "targets", json_path)
        dom_actions = _validate_string_map(dom_raw.get("actions", {}), "actions", json_path)
        dom_focuses = _validate_string_map(dom_raw.get("focuses", {}), "focuses", json_path)
        dom_restrictions = _validate_string_map(dom_raw.get("restrictions", {}), "restrictions", json_path)
        dom_outputs = _validate_string_map(dom_raw.get("outputs", {}), "outputs", json_path)

        domains[code] = DomainDictionary(
            code=code,
            name=name,
            targets=targets,
            actions=dom_actions,
            focuses=dom_focuses,
            restrictions=dom_restrictions,
            outputs=dom_outputs,
        )

    return DictionaryRegistry(
        version=version,
        actions=actions,
        focuses=focuses,
        restrictions=restrictions,
        outputs=outputs,
        domains=domains,
    )


def split_payload(raw_text: str) -> tuple[str, str | None]:
    """Separa a linha de cabeçalho @1 do bloco ---PAYLOAD--- preservado byte a byte."""
    if not raw_text:
        raise ProtocolSyntaxError("Mensagem vazia.")

    lines = raw_text.splitlines(keepends=True)
    delim_idx: int | None = None
    for idx, line in enumerate(lines):
        if line.rstrip("\r\n") == PAYLOAD_DELIMITER:
            delim_idx = idx
            break

    if delim_idx is None:
        non_empty = [line for line in lines if line.strip()]
        if len(non_empty) != 1:
            raise ProtocolSyntaxError("O cabeçalho @1 deve estar em uma única linha.")
        return non_empty[0].rstrip("\r\n"), None

    header_lines = [line for line in lines[:delim_idx] if line.strip()]
    if len(header_lines) != 1:
        raise ProtocolSyntaxError("Deve haver exatamente uma linha de cabeçalho antes de ---PAYLOAD---.")

    payload = "".join(lines[delim_idx + 1 :])
    return header_lines[0].rstrip("\r\n"), payload


def split_unquoted(text: str, delimiter: str) -> list[str]:
    """Divide uma string pelo delimitador somente fora de aspas duplas."""
    parts: list[str] = []
    buf: list[str] = []
    in_quotes = False
    escaped = False

    for ch in text:
        if in_quotes:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quotes = False
        else:
            if ch == '"':
                in_quotes = True
                buf.append(ch)
            elif ch == delimiter:
                parts.append("".join(buf))
                buf = []
            else:
                buf.append(ch)

    if in_quotes:
        raise ProtocolSyntaxError("Aspas duplas não fechadas na mensagem.")

    parts.append("".join(buf))
    return parts


def parse_value_token(raw_item: str) -> ValueToken:
    """Converte um item textual em ValueToken (código/livre ou literal entre aspas)."""
    if not raw_item:
        raise ProtocolSyntaxError("Valor de campo vazio.")

    if raw_item[0] == '"':
        if len(raw_item) < 2 or raw_item[-1] != '"':
            raise ProtocolSyntaxError(f"Literal entre aspas malformado: {raw_item}")
        inner = raw_item[1:-1]
        if not inner:
            raise ProtocolSyntaxError("Literal entre aspas não pode ser vazio.")
        out: list[str] = []
        i = 0
        while i < len(inner):
            ch = inner[i]
            if ch == "\\":
                if i + 1 >= len(inner) or inner[i + 1] not in ('"', "\\"):
                    raise ProtocolSyntaxError(f"Sequência de escape inválida em literal: {raw_item}")
                out.append(inner[i + 1])
                i += 2
            elif ch == '"':
                raise ProtocolSyntaxError(f"Aspas não escapadas dentro de literal: {raw_item}")
            else:
                out.append(ch)
                i += 1
        return ValueToken(value="".join(out), is_literal=True)

    if '"' in raw_item:
        raise ProtocolSyntaxError(f"Aspas inesperadas fora de literal: {raw_item}")
    if "\n" in raw_item or "\r" in raw_item:
        raise ProtocolSyntaxError("Quebra de linha não permitida no cabeçalho.")
    return ValueToken(value=raw_item, is_literal=False)


def format_value_token(token: ValueToken, *, allow_comma: bool = True) -> str:
    """Serializa um ValueToken para a representação textual do protocolo @1."""
    if not token.value:
        raise ProtocolSyntaxError("Valor de token não pode ser vazio.")
    if "\n" in token.value or "\r" in token.value:
        raise ProtocolSyntaxError("Quebra de linha não permitida em valor de cabeçalho.")
    if token.is_literal:
        escaped = token.value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    forbidden = ("|", '"') if allow_comma else ("|", ",", '"')
    if any(ch in token.value for ch in forbidden):
        raise ProtocolSyntaxError(
            f"Valor não-citado '{token.value}' contém caractere reservado; use literal entre aspas."
        )
    return token.value


def _parse_token_list(raw_value: str, field_name: str) -> tuple[ValueToken, ...]:
    items = split_unquoted(raw_value, ",")
    tokens: list[ValueToken] = []
    seen: set[tuple[str, bool]] = set()
    for raw_item in items:
        if not raw_item:
            raise ProtocolSyntaxError(f"Item vazio na lista do campo '{field_name}'.")
        token = parse_value_token(raw_item)
        key = (token.value, token.is_literal)
        if key in seen:
            raise ProtocolSyntaxError(f"Item duplicado '{token.value}' no campo '{field_name}'.")
        seen.add(key)
        tokens.append(token)
    return tuple(tokens)


def validate_request(msg: RequestMessage, registry: DictionaryRegistry | None = None) -> RequestMessage:
    """Valida semanticamente uma RequestMessage contra os dicionários carregados."""
    if msg.version != PROTOCOL_VERSION:
        raise ProtocolSyntaxError(f"Versão de protocolo não suportada: '{msg.version}'. Esperado: '{PROTOCOL_VERSION}'.")

    reg = registry or load_dictionaries()

    if msg.domain is not None:
        if not msg.domain or not _CODE_PATTERN.match(msg.domain):
            raise ProtocolSyntaxError(f"Código de domínio inválido: '{msg.domain}'.")
        reg.get_domain(msg.domain)

    format_value_token(msg.action, allow_comma=False)
    if not msg.action.is_literal:
        reg.resolve_code("actions", msg.action.value, msg.domain)

    if msg.target is not None:
        format_value_token(msg.target, allow_comma=True)
        if msg.domain is not None and not msg.target.is_literal:
            reg.resolve_target(msg.target.value, msg.domain)

    for field_name, category, values in (
        ("F", "focuses", msg.focuses),
        ("R", "restrictions", msg.restrictions),
    ):
        seen: set[tuple[str, bool]] = set()
        for token in values:
            format_value_token(token, allow_comma=False)
            key = (token.value, token.is_literal)
            if key in seen:
                raise ProtocolSyntaxError(f"Item duplicado '{token.value}' no campo '{field_name}'.")
            seen.add(key)
            if not token.is_literal:
                reg.resolve_code(category, token.value, msg.domain)

    seen_inputs: set[tuple[str, bool]] = set()
    for token in msg.inputs:
        format_value_token(token, allow_comma=False)
        key = (token.value, token.is_literal)
        if key in seen_inputs:
            raise ProtocolSyntaxError(f"Item duplicado '{token.value}' no campo 'I'.")
        seen_inputs.add(key)

    if msg.output is not None:
        format_value_token(msg.output, allow_comma=False)
        if not msg.output.is_literal:
            reg.resolve_code("outputs", msg.output.value, msg.domain)

    if msg.extra is not None:
        format_value_token(msg.extra, allow_comma=True)

    return msg


def validate_response(msg: ResponseMessage) -> ResponseMessage:
    """Valida uma ResponseMessage no protocolo @1."""
    if msg.version != PROTOCOL_VERSION:
        raise ProtocolSyntaxError(f"Versão de protocolo não suportada: '{msg.version}'. Esperado: '{PROTOCOL_VERSION}'.")
    if msg.status not in VALID_STATUSES:
        raise UnknownCodeError(
            f"Status desconhecido em 'S': '{msg.status}'. Esperado: {', '.join(VALID_STATUSES)}."
        )
    for field_name, values in (("C", msg.changes), ("M", msg.summary)):
        seen: set[tuple[str, bool]] = set()
        for token in values:
            format_value_token(token, allow_comma=False)
            key = (token.value, token.is_literal)
            if key in seen:
                raise ProtocolSyntaxError(f"Item duplicado '{token.value}' no campo '{field_name}'.")
            seen.add(key)
    if msg.warnings is not None:
        format_value_token(msg.warnings, allow_comma=True)
    return msg


def parse_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage:
    """Faz o parsing e validação estrita de uma mensagem @1 (requisição ou resposta)."""
    header, payload = split_payload(raw_text)
    segments = split_unquoted(header, "|")

    if not segments or segments[0] != PROTOCOL_VERSION:
        found = segments[0] if segments else ""
        raise ProtocolSyntaxError(f"Versão de protocolo inválida: '{found}'. Esperado: '{PROTOCOL_VERSION}'.")

    if len(segments) < 2:
        raise ProtocolSyntaxError("Mensagem @1 não contém campos após o prefixo de versão.")

    parsed_fields: list[tuple[str, str]] = []
    seen_keys: set[str] = set()
    for seg in segments[1:]:
        if ":" not in seg:
            raise ProtocolSyntaxError(f"Campo malformado (esperado CHAVE:VALOR): '{seg}'.")
        key, raw_value = seg.split(":", 1)
        if not key:
            raise ProtocolSyntaxError(f"Chave vazia no segmento: '{seg}'.")
        if not raw_value:
            raise ProtocolSyntaxError(f"Valor vazio para o campo '{key}'.")
        if key in seen_keys:
            raise ProtocolSyntaxError(f"Campo duplicado na mensagem: '{key}'.")
        if key not in _REQUEST_KEYS and key not in _RESPONSE_KEYS:
            raise ProtocolSyntaxError(f"Campo desconhecido no protocolo @1: '{key}'.")
        seen_keys.add(key)
        parsed_fields.append((key, raw_value))

    has_req = any(k in _REQUEST_KEYS for k in seen_keys)
    has_res = any(k in _RESPONSE_KEYS for k in seen_keys)
    if has_req and has_res:
        raise ProtocolSyntaxError("Não é permitido misturar campos de requisição e resposta na mesma mensagem.")

    if has_req:
        last_idx = -1
        for key, _ in parsed_fields:
            idx = _REQUEST_INDEX[key]
            if idx < last_idx:
                raise CanonicalOrderError(
                    f"Campo '{key}' fora da ordem canônica ({'|'.join(REQUEST_ORDER)})."
                )
            last_idx = idx

        field_map = dict(parsed_fields)
        if "A" not in field_map:
            raise ProtocolSyntaxError("Campo obrigatório 'A' (ação) ausente na requisição.")

        domain: str | None = None
        if "D" in field_map:
            domain_token = parse_value_token(field_map["D"])
            if domain_token.is_literal:
                raise ProtocolSyntaxError("Campo 'D' (domínio) deve ser um código sem aspas.")
            domain = domain_token.value

        msg = RequestMessage(
            domain=domain,
            action=parse_value_token(field_map["A"]),
            target=parse_value_token(field_map["T"]) if "T" in field_map else None,
            focuses=_parse_token_list(field_map["F"], "F") if "F" in field_map else (),
            restrictions=_parse_token_list(field_map["R"], "R") if "R" in field_map else (),
            inputs=_parse_token_list(field_map["I"], "I") if "I" in field_map else (),
            output=parse_value_token(field_map["O"]) if "O" in field_map else None,
            extra=parse_value_token(field_map["X"]) if "X" in field_map else None,
            payload=payload,
        )
        return validate_request(msg, registry)

    # Resposta (@1|S:...|C:...|M:...|W:...)
    last_idx = -1
    for key, _ in parsed_fields:
        idx = _RESPONSE_INDEX[key]
        if idx < last_idx:
            raise CanonicalOrderError(
                f"Campo '{key}' fora da ordem canônica de resposta ({'|'.join(RESPONSE_ORDER)})."
            )
        last_idx = idx

    field_map = dict(parsed_fields)
    if "S" not in field_map:
        raise ProtocolSyntaxError("Campo obrigatório 'S' (status) ausente na resposta.")

    status_token = parse_value_token(field_map["S"])
    if status_token.is_literal:
        raise ProtocolSyntaxError("Campo 'S' (status) deve ser um código sem aspas (ok, err ou ask).")

    res = ResponseMessage(
        status=status_token.value,
        changes=_parse_token_list(field_map["C"], "C") if "C" in field_map else (),
        summary=_parse_token_list(field_map["M"], "M") if "M" in field_map else (),
        warnings=parse_value_token(field_map["W"]) if "W" in field_map else None,
        payload=payload,
    )
    return validate_response(res)


def validate_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage:
    """Valida estritamente uma mensagem @1 e retorna o modelo parseado."""
    return parse_message(raw_text, registry)


def serialize_request(msg: RequestMessage, registry: DictionaryRegistry | None = None) -> str:
    """Valida e serializa uma RequestMessage na ordem canônica estrita."""
    validate_request(msg, registry)
    parts: list[str] = [msg.version]
    if msg.domain is not None:
        parts.append(f"D:{msg.domain}")
    parts.append(f"A:{format_value_token(msg.action, allow_comma=False)}")
    if msg.target is not None:
        parts.append(f"T:{format_value_token(msg.target, allow_comma=True)}")
    if msg.focuses:
        parts.append("F:" + ",".join(format_value_token(t, allow_comma=False) for t in msg.focuses))
    if msg.restrictions:
        parts.append("R:" + ",".join(format_value_token(t, allow_comma=False) for t in msg.restrictions))
    if msg.inputs:
        parts.append("I:" + ",".join(format_value_token(t, allow_comma=False) for t in msg.inputs))
    if msg.output is not None:
        parts.append(f"O:{format_value_token(msg.output, allow_comma=False)}")
    if msg.extra is not None:
        parts.append(f"X:{format_value_token(msg.extra, allow_comma=True)}")

    header = "|".join(parts)
    if msg.payload is not None:
        return f"{header}\n{PAYLOAD_DELIMITER}\n{msg.payload}"
    return header


def serialize_response(msg: ResponseMessage) -> str:
    """Valida e serializa uma ResponseMessage na ordem canônica estrita."""
    validate_response(msg)
    parts: list[str] = [msg.version, f"S:{msg.status}"]
    if msg.changes:
        parts.append("C:" + ",".join(format_value_token(t, allow_comma=False) for t in msg.changes))
    if msg.summary:
        parts.append("M:" + ",".join(format_value_token(t, allow_comma=False) for t in msg.summary))
    if msg.warnings is not None:
        parts.append(f"W:{format_value_token(msg.warnings, allow_comma=True)}")

    header = "|".join(parts)
    if msg.payload is not None:
        return f"{header}\n{PAYLOAD_DELIMITER}\n{msg.payload}"
    return header
