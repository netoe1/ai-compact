"""Contagem de tokens (tiktoken opcional + estimador offline) e análise de economia."""

from __future__ import annotations

import importlib
import math
import re
from dataclasses import dataclass

from decoder import decode_message
from protocol import DictionaryRegistry, load_dictionaries, split_payload

MIN_PERCENT_SAVINGS: float = 15.0
MIN_TOKEN_SAVINGS: int = 5
DEFAULT_TIKTOKEN_ENCODING: str = "cl100k_base"

_OFFLINE_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ_]+|[0-9]+|[^\sA-Za-zÀ-ÖØ-öø-ÿ0-9_]")


@dataclass(frozen=True)
class TokenReport:
    """Relatório determinístico de comparação de custo em tokens."""

    original_text: str
    compact_text: str
    original_tokens: int
    compact_tokens: int
    saved_tokens: int
    saved_percent: float
    recommended: bool
    backend: str


def estimate_offline_tokens(text: str) -> int:
    """Estimador offline determinístico calibrado para texto em português e protocolo @1."""
    if not text:
        return 0
    total = 0
    for piece in _OFFLINE_TOKEN_RE.findall(text):
        first = piece[0]
        if first.isdigit():
            total += max(1, math.ceil(len(piece) / 3))
        elif first.isalpha() or first == "_":
            total += max(1, math.ceil(len(piece.encode("utf-8")) / 4.5))
        else:
            total += 1
    return total


def count_tokens(
    text: str,
    *,
    encoding_name: str = DEFAULT_TIKTOKEN_ENCODING,
    prefer_tiktoken: bool = True,
) -> tuple[int, str]:
    """Conta tokens usando tiktoken (se instalado) ou fallback offline determinístico."""
    if prefer_tiktoken:
        try:
            tiktoken = importlib.import_module("tiktoken")
            encoding = tiktoken.get_encoding(encoding_name)
            return len(encoding.encode(text)), f"tiktoken ({encoding_name})"
        except Exception:
            pass
    return estimate_offline_tokens(text), "offline-estimator"


def compare_texts(
    original_text: str,
    compact_text: str,
    *,
    encoding_name: str = DEFAULT_TIKTOKEN_ENCODING,
    prefer_tiktoken: bool = True,
) -> TokenReport:
    """Compara o custo em tokens entre a instrução expandida e a compactada."""
    original_tokens, backend = count_tokens(
        original_text,
        encoding_name=encoding_name,
        prefer_tiktoken=prefer_tiktoken,
    )
    compact_tokens, _ = count_tokens(
        compact_text,
        encoding_name=encoding_name,
        prefer_tiktoken=prefer_tiktoken,
    )
    saved_tokens = original_tokens - compact_tokens
    saved_percent = (saved_tokens / original_tokens * 100.0) if original_tokens > 0 else 0.0
    recommended = (saved_percent >= MIN_PERCENT_SAVINGS) and (saved_tokens >= MIN_TOKEN_SAVINGS)

    return TokenReport(
        original_text=original_text,
        compact_text=compact_text,
        original_tokens=original_tokens,
        compact_tokens=compact_tokens,
        saved_tokens=saved_tokens,
        saved_percent=round(saved_percent, 2),
        recommended=recommended,
        backend=backend,
    )


def evaluate_compact_message(
    raw_text: str,
    registry: DictionaryRegistry | None = None,
    *,
    encoding_name: str = DEFAULT_TIKTOKEN_ENCODING,
    prefer_tiktoken: bool = True,
) -> TokenReport:
    """Valida, decodifica e avalia a economia real do cabeçalho de uma mensagem @1."""
    reg = registry or load_dictionaries()
    compact_header, _ = split_payload(raw_text)
    expanded_full = decode_message(raw_text, reg)
    expanded_header, _ = split_payload(expanded_full)
    return compare_texts(
        expanded_header,
        compact_header,
        encoding_name=encoding_name,
        prefer_tiktoken=prefer_tiktoken,
    )


def format_token_report(report: TokenReport) -> str:
    """Formata o TokenReport para exibição legível no terminal em português."""
    verdict = (
        "RECOMENDADO: a compactação traz ganho real de tokens."
        if report.recommended
        else "ALERTA: o envio em português direto é mais vantajoso (critério mínimo: >= 15% e >= 5 tokens)."
    )
    return "\n".join(
        [
            f"Motor de contagem : {report.backend}",
            f"Tokens originais  : {report.original_tokens}",
            f"Tokens compactados: {report.compact_tokens}",
            f"Economia          : {report.saved_tokens} tokens ({report.saved_percent:.1f}%)",
            f"Veredito          : {verdict}",
        ]
    )
