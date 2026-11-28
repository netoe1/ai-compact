# Design Técnico — `ai-compact` (v0.1 MVP)

## 1. Arquitetura Geral

O projeto implementa uma **linguagem compacta de propósito geral** (`@1`) com núcleo 100% agnóstico de domínio. A arquitetura separa a gramática formal (núcleo imutável) dos vocabulários (dicionários JSON plugáveis) e da interface de linha de comando:

```mermaid
flowchart LR
    CLI["main.py (CLI / argparse)"] --> ENC["encoder.py"]
    CLI --> DEC["decoder.py"]
    CLI --> TOK["tokenizer.py"]
    CLI --> PRO["protocol.py (Gramática Geral)"]
    ENC --> PRO
    DEC --> PRO
    TOK --> DEC
    TOK --> PRO
    PRO --> BASE["dictionaries/base.json (Universal)"]
    PRO --> DOM["dictionaries/<dominio>.json (Plugável)"]
    CLI --> BOOT["prompts/bootstrap.txt"]
```

### Responsabilidades por Módulo
- `protocol.py`: gramática formal `@1`, lexer/splitter consciente de aspas (`"..."`), dataclasses, exceções, parser, serializador, validador e carregador/resolvedor de dicionários.
- `encoder.py`: construção de mensagens `@1` (modo sessão), geração de pacotes autônomos (`--standalone`) e leitura segura de `--payload-file`.
- `decoder.py`: expansão determinística de requisições e respostas `@1` para português legível, combinando códigos resolvidos e literais explícitos, preservando `---PAYLOAD---`.
- `tokenizer.py`: contagem de tokens (`tiktoken` opcional + estimador offline calibrado) e aplicação da regra de recomendação (`>= 15%` e `>= 5` tokens).
- `main.py`: interface CLI, formatação de saída (`stdout`/`stderr`), renderização de `bootstrap` e runner de `test`.

---

## 2. Gramática Formal de Propósito Geral (`@1`)

### 2.1 Estrutura Geral com Payload
```ebnf
message        = header [ newline "---PAYLOAD---" newline payload ] ;
header         = request_header | response_header ;
payload        = *ANY_CHAR ;   (* qualquer dado: texto, JSON, CSV, código, etc. *)
```

### 2.2 Cabeçalho de Requisição
```ebnf
request_header = "@1"
                 [ "|D:" domain_code ]
                 "|A:" semantic_atom
                 [ "|T:" target_atom ]
                 [ "|F:" semantic_list ]
                 [ "|R:" semantic_list ]
                 [ "|I:" free_list ]
                 [ "|O:" semantic_atom ]
                 [ "|X:" free_atom ] ;

semantic_atom  = code | quoted_literal ;
target_atom    = code | quoted_literal | free_token ;
semantic_list  = semantic_atom *( "," semantic_atom ) ;
free_list      = free_atom *( "," free_atom ) ;
free_atom      = quoted_literal | free_token ;

code           = 1*( ALPHA | DIGIT | "_" | "-" ) ;
free_token     = 1*( ANY_CHAR_EXCEPT_PIPE_COMMA_QUOTE_NEWLINE ) ;
quoted_literal = '"' *( '\"' | '\\' | ANY_CHAR_EXCEPT_QUOTE_NEWLINE ) '"' ;
```

**Regras semânticas da gramática:**
1. Ordem canônica fixa de requisição: `("D", "A", "T", "F", "R", "I", "O", "X")`.
2. `A` é obrigatório; campos não informados são omitidos.
3. Em campos semânticos (`A`, `F`, `R`, `O`):
   - `code` (sem aspas) **deve** existir no dicionário ativo (domínio → base), caso contrário **fail-fast** (`UnknownCodeError`).
   - `quoted_literal` (`"..."`) é sempre aceito pela gramática geral e expandido literalmente (sem exigir cadastro em dicionário).
4. Em `T` (alvo):
   - Se `D` estiver presente e `T` for `code` (sem aspas), deve existir em `targets` do domínio `D` (**fail-fast** se desconhecido).
   - Se `T` for `quoted_literal` (`"..."`), é aceito em qualquer caso (com ou sem `D`).
   - Se `D` estiver ausente, `T` sem aspas é aceito como alvo livre (`free_token`).
5. Em `I` e `X`, qualquer `free_atom` (com ou sem aspas) é aceito.
6. Separadores `|` (entre campos) e `,` (em listas `F`, `R`, `I`, `C`, `M`) são interpretados **somente fora de aspas duplas**. Aspas não fechadas geram `ProtocolSyntaxError`.

### 2.3 Cabeçalho de Resposta
```ebnf
response_header = "@1"
                  "|S:" status_code
                  [ "|C:" free_list ]
                  [ "|M:" free_list ]
                  [ "|W:" free_atom ] ;

status_code     = "ok" | "err" | "ask" ;
```
Ordem canônica fixa de resposta: `("S", "C", "M", "W")`.

### 2.4 Formato Autônomo (`--standalone`)
```ebnf
standalone_msg = "P1;" [ "DICT[" dict_entries "];" ] "REQ[" request_header "]"
                 [ newline "---PAYLOAD---" newline payload ] ;
dict_entries   = entry *( ";" entry ) ;
entry          = code "=" meaning ;
```
- `DICT[...]` inclui **apenas** os códigos de dicionário não-citados efetivamente usados em `A`, `T` (se resolvido no domínio), `F`, `R`, `O`, nessa ordem canônica, sem duplicatas.
- Literais explícitos (`"..."`) não entram em `DICT[...]` por já serem legíveis.
- Se não houver nenhum código de dicionário na requisição (ex.: mensagem inteiramente em literais), gera `P1;REQ[<header>]`.

---

## 3. Esquema dos Dicionários JSON

### 3.1 `dictionaries/base.json` (Vocabulário Universal de Propósito Geral)
```json
{
  "version": "1",
  "actions": {
    "a": "analisar",
    "c": "corrigir",
    "g": "gerar",
    "r": "resumir",
    "w": "reescrever",
    "e": "explicar",
    "p": "planejar",
    "t": "traduzir",
    "v": "validar",
    "d": "documentar",
    "cp": "comparar",
    "ex": "extrair"
  },
  "focuses": {
    "cl": "clareza",
    "pr": "precisão",
    "cn": "concisão",
    "es": "estrutura",
    "pf": "eficiência",
    "sc": "segurança",
    "ac": "acessibilidade",
    "cr": "criatividade",
    "tc": "rigor técnico"
  },
  "restrictions": {
    "nf": "não inventar fatos",
    "ns": "não alterar sentido original",
    "mi": "realizar a menor alteração possível",
    "st": "manter tom formal",
    "sp": "usar linguagem simples",
    "ne": "não adicionar elementos externos"
  },
  "outputs": {
    "raw": "retornar somente o resultado",
    "full": "retornar resposta completa",
    "list": "retornar em lista de tópicos",
    "tbl": "retornar em tabela",
    "json": "retornar em JSON",
    "diff": "retornar somente as alterações",
    "step": "retornar passo a passo",
    "code": "retornar somente o código"
  }
}
```

### 3.2 `dictionaries/<dominio>.json` (Esquema Plugável — Exemplo `governanca.json`)
Qualquer domínio pode definir `targets` e, opcionalmente, estender `actions`, `focuses`, `restrictions` e `outputs`:

```json
{
  "code": "g",
  "name": "Governança",
  "targets": {
    "gt": "Gantt",
    "v3": "Visão 360",
    "kb": "Kanban",
    "hm": "Home",
    "sb": "Sidebar",
    "pj": "Projetos",
    "et": "Entregas",
    "at": "Atividades",
    "sv": "Services",
    "mp": "Mappers",
    "tp": "Types",
    "api": "API"
  },
  "actions": {
    "rf": "refatorar",
    "i": "implementar",
    "ts": "testar",
    "s": "especificar"
  },
  "focuses": {
    "ar": "arquitetura",
    "rs": "responsividade",
    "ux": "experiência do usuário",
    "in": "integração"
  },
  "restrictions": {
    "nb": "não quebrar comportamento",
    "nm": "não mudar visual",
    "bt": "manter compatibilidade com o beta"
  },
  "outputs": {}
}
```

### 3.3 Descoberta e Resolução de Dicionários
- `load_dictionaries(dictionaries_dir: Path | None = None) -> DictionaryRegistry`:
  1. Carrega `base.json` (obrigatório).
  2. Varre todos os demais `*.json` em `dictionaries/`, lendo `code`, `name`, `targets` e os blocos opcionais `actions`, `focuses`, `restrictions`, `outputs`.
  3. Falha com `DictionaryError` em JSON inválido, chaves obrigatórias ausentes ou códigos de domínio duplicados.
- **Resolução hierárquica (`resolve_code(category, code, domain=None)`):**
  1. Se `domain` informado e `code` existe na categoria do domínio -> retorna significado do domínio.
  2. Senão, se `code` existe na categoria de `base.json` -> retorna significado base.
  3. Senão -> levanta `UnknownCodeError`.

---

## 4. Contratos de Dados e Módulos

### 4.1 Exceções (`protocol.py`)
```python
class CompactError(Exception): ...
class ProtocolSyntaxError(CompactError): ...
class CanonicalOrderError(CompactError): ...
class UnknownCodeError(CompactError): ...
class DictionaryError(CompactError): ...
```

### 4.2 Modelos (`protocol.py`)
Para distinguir códigos de dicionário de literais explícitos de forma limpa e determinística:

```python
@dataclass(frozen=True)
class ValueToken:
    value: str
    is_literal: bool = False  # True quando originado de "..."

@dataclass(frozen=True)
class RequestMessage:
    action: ValueToken
    domain: str | None = None
    target: ValueToken | None = None
    focuses: tuple[ValueToken, ...] = ()
    restrictions: tuple[ValueToken, ...] = ()
    inputs: tuple[ValueToken, ...] = ()
    output: ValueToken | None = None
    extra: ValueToken | None = None
    payload: str | None = None
    version: str = "@1"

@dataclass(frozen=True)
class ResponseMessage:
    status: str
    changes: tuple[ValueToken, ...] = ()
    summary: tuple[ValueToken, ...] = ()
    warnings: ValueToken | None = None
    payload: str | None = None
    version: str = "@1"
```

### 4.3 Funções Principais de `protocol.py`
- `split_payload(raw_text: str) -> tuple[str, str | None]`: separa cabeçalho e payload na primeira linha `---PAYLOAD---`, preservando o payload byte a byte.
- `split_unquoted(text: str, delimiter: str) -> list[str]`: divide `text` pelo delimitador apenas fora de aspas duplas, respeitando `\"` e `\\`; levanta `ProtocolSyntaxError` se houver aspas não fechadas.
- `parse_value_token(raw_item: str) -> ValueToken` e `format_value_token(token: ValueToken) -> str`: convertem entre representação textual (`code` ou `"literal"`) e `ValueToken`.
- `parse_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage`
- `validate_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage`
- `serialize_request(msg: RequestMessage, registry: DictionaryRegistry | None = None) -> str`
- `serialize_response(msg: ResponseMessage) -> str`

### 4.4 `encoder.py`
- `encode_request(...) -> str`: aceita códigos de dicionário ou literais explícitos (`"..."`), valida contra a gramática e dicionários, e serializa em modo sessão ou `--standalone`.
- `encode_standalone(msg: RequestMessage, registry: DictionaryRegistry) -> str`: embute em `DICT[...]` apenas os `ValueToken` com `is_literal=False` que sejam códigos de dicionário.
- `read_payload_file(path: Path) -> str`: lê qualquer arquivo UTF-8 preservando quebras de linha exatas (`newline=""`).

### 4.5 `decoder.py`
- `decode_message(raw_text: str, registry: DictionaryRegistry | None = None) -> str`
- `decode_request(msg: RequestMessage, registry: DictionaryRegistry) -> str`:
  - Resolve cada `ValueToken`: se `is_literal=True`, usa `token.value`; senão, consulta o dicionário (ou usa `token.value` para `T` sem domínio, `I` e `X`).
  - Monta a frase determinística:
    1. `[Domínio: <Nome>] ` (se `D` presente)
    2. `<Ação capitalizada>` + (` <Alvo>` se `T` presente)
    3. Segmentos opcionais separados por ` | `: `Foco: ...`, `Restrições: ...`, `Entrada: ...`, `Saída: ...`, `Extra: ...`
    4. Finaliza com `.`
    5. Anexa `\n---PAYLOAD---\n<payload>` se `msg.payload is not None`.
- `decode_response(msg: ResponseMessage) -> str`:
  - Expande `S` (`ok` -> `Sucesso`, `err` -> `Erro`, `ask` -> `Dúvida/Confirmação`), `C` (`Itens`), `M` (`Resumo`), `W` (`Alertas`) e preserva `---PAYLOAD---`.

### 4.6 `tokenizer.py`
- `MIN_PERCENT_SAVINGS = 15.0`, `MIN_TOKEN_SAVINGS = 5`.
- Backend primário: `tiktoken` (`cl100k_base`) quando instalado.
- Fallback offline calibrado: regex determinístico para palavras, subwords de palavras longas, números e pontuação estrutural (`|`, `:`, `,`, `"`, `;`, `[`, `]`).
- `evaluate_compact_message(raw_text: str, registry: DictionaryRegistry | None = None) -> TokenReport`: compara cabeçalho compactado vs cabeçalho expandido pelo `decoder`.

### 4.7 `prompts/bootstrap.txt` e `main.py`
- `prompts/bootstrap.txt` ensina à IA a gramática geral `@1` (incluindo códigos + literais `"..."`, protocolo de resposta e `---PAYLOAD---`) com placeholders `{{BASE_DICTIONARY}}` e `{{DOMAIN_SECTION}}`.
- `main.py` expõe `encode`, `decode`, `validate`, `tokens`, `bootstrap` e `test` via `argparse`, com `stdout`/`stderr` limpos e exit codes `0`, `1` e `2`.
