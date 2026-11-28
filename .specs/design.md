# Design Técnico — `ai-compact` (v0.1 MVP)

## 1. Arquitetura Geral

O projeto segue uma arquitetura modular limpa com fluxo unidirecional e separação estrita entre núcleo de domínio (funções puras) e camada de entrada/saída (CLI):

```mermaid
flowchart LR
    CLI["main.py (CLI / argparse)"] --> ENC["encoder.py"]
    CLI --> DEC["decoder.py"]
    CLI --> TOK["tokenizer.py"]
    CLI --> PRO["protocol.py"]
    ENC --> PRO
    DEC --> PRO
    TOK --> DEC
    TOK --> PRO
    PRO --> DICT["dictionaries/*.json"]
    CLI --> BOOT["prompts/bootstrap.txt"]
```

### Responsabilidades por Módulo
- `protocol.py`: fonte única da gramática `@1`, dataclasses, hierarquia de exceções, parser, serializador, validador e carregador de dicionários.
- `encoder.py`: construção de mensagens `@1` (modo sessão), geração de pacotes autônomos (`--standalone`) e leitura segura de `--payload-file`.
- `decoder.py`: expansão determinística de requisições e respostas `@1` para português estruturado, preservando `---PAYLOAD---`.
- `tokenizer.py`: contagem de tokens (`tiktoken` opcional + estimador offline calibrado) e aplicação da regra de recomendação (`>= 15%` e `>= 5` tokens).
- `main.py`: interface CLI, formatação de saída (`stdout`/`stderr`), renderização de `bootstrap` e runner de `test`.

---

## 2. Gramática Formal do Protocolo (`@1`)

### 2.1 Estrutura Geral com Payload
```ebnf
message        = header [ newline "---PAYLOAD---" newline payload ] ;
header         = request_header | response_header ;
payload        = *ANY_CHAR ;   (* preservado integralmente sem parsing *)
```

### 2.2 Cabeçalho de Requisição
```ebnf
request_header = "@1"
                 [ "|D:" domain_code ]
                 "|A:" action_code
                 [ "|T:" target_code ]
                 [ "|F:" code_list ]
                 [ "|R:" code_list ]
                 [ "|I:" value_list ]
                 [ "|O:" output_code ]
                 [ "|X:" extra_value ] ;

code_list      = code *( "," code ) ;
value_list     = token *( "," token ) ;
```
Ordem canônica fixa: `("D", "A", "T", "F", "R", "I", "O", "X")`.

### 2.3 Cabeçalho de Resposta
```ebnf
response_header = "@1"
                  "|S:" status_code
                  [ "|C:" value_list ]
                  [ "|M:" value_list ]
                  [ "|W:" extra_value ] ;

status_code     = "ok" | "err" | "ask" ;
```
Ordem canônica fixa: `("S", "C", "M", "W")`.

### 2.4 Formato Autônomo (`--standalone`)
```ebnf
standalone_msg = "P1;DICT[" dict_entries "];REQ[" request_header "]"
                 [ newline "---PAYLOAD---" newline payload ] ;
dict_entries   = entry *( ";" entry ) ;
entry          = code "=" meaning ;
```
Ordem determinística das entradas em `DICT[...]`: segue a ordem dos campos da requisição (`A`, `T`, `F`, `R`, `O` — e `D` quando aplicável, ou conforme os códigos de dicionário efetivamente usados).

**Exemplo:**
- Requisição: `@1|D:g|A:r|T:gt|F:rs|R:nm`
- Se incluir domínio ou apenas códigos semânticos:
  - `D:g` -> `g=Governança` (opcional/decidido de forma consistente; atenção ao exemplo do README: `P1;DICT[r=refatorar;gt=Gantt;rs=responsividade;nm=não mudar visual];REQ[@1|D:g|A:r|T:gt|F:rs|R:nm]`).
  - **Regra adotada para aderência exata ao README:** no `DICT[...]`, incluir os códigos resolvidos dos campos `A`, `T`, `F`, `R`, `O` na ordem canônica da mensagem (e incluir `D` somente se não conflitar ou documentar claramente; para bater 100% com o exemplo do README, `DICT[...]` lista `A`, `T`, `F`, `R`, `O` nessa ordem, sem duplicatas).

---

## 3. Esquema dos Dicionários JSON

### 3.1 `dictionaries/base.json`
```json
{
  "version": "1",
  "actions": {
    "a": "analisar",
    "r": "refatorar",
    "c": "corrigir",
    "i": "implementar",
    "t": "testar",
    "s": "especificar",
    "d": "documentar",
    "e": "explicar",
    "p": "planejar"
  },
  "focuses": {
    "ar": "arquitetura",
    "rs": "responsividade",
    "pf": "performance",
    "ux": "experiência do usuário",
    "sc": "segurança",
    "ac": "acessibilidade",
    "in": "integração"
  },
  "restrictions": {
    "nb": "não quebrar comportamento",
    "nm": "não mudar visual",
    "mi": "realizar a menor alteração possível",
    "bt": "manter compatibilidade com o beta",
    "ne": "não adicionar dependências"
  },
  "outputs": {
    "raw": "retornar somente o resultado",
    "full": "retornar resposta completa",
    "code": "retornar somente o código",
    "diff": "retornar somente as alterações",
    "step": "retornar passo a passo"
  }
}
```

### 3.2 `dictionaries/governanca.json`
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
  }
}
```

### 3.3 Descoberta de Domínios
- `load_dictionaries(dictionaries_dir: Path | None = None) -> DictionaryRegistry`:
  1. Carrega `base.json` (obrigatório).
  2. Varre todos os demais `*.json` em `dictionaries/`, lendo `code`, `name` e `targets`.
  3. Falha com `DictionaryError` se houver JSON malformado, campos obrigatórios ausentes ou códigos de domínio duplicados.

---

## 4. Contratos de Dados e Módulos

### 4.1 Exceções (`protocol.py`)
```python
class CompactError(Exception):
    """Erro base do ai-compact."""

class ProtocolSyntaxError(CompactError):
    """Sintaxe inválida, versão incorreta ou campo malformado."""

class CanonicalOrderError(CompactError):
    """Campos fora da ordem canônica do protocolo @1."""

class UnknownCodeError(CompactError):
    """Código de ação, foco, restrição, saída, domínio ou alvo desconhecido."""

class DictionaryError(CompactError):
    """Erro ao carregar ou validar arquivos de dicionário."""
```

### 4.2 Modelos (`protocol.py`)
```python
@dataclass(frozen=True)
class RequestMessage:
    action: str
    domain: str | None = None
    target: str | None = None
    focuses: tuple[str, ...] = ()
    restrictions: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    output: str | None = None
    extra: str | None = None
    payload: str | None = None
    version: str = "@1"

@dataclass(frozen=True)
class ResponseMessage:
    status: str
    changes: tuple[str, ...] = ()
    summary: tuple[str, ...] = ()
    warnings: str | None = None
    payload: str | None = None
    version: str = "@1"
```

### 4.3 Funções Principais de `protocol.py`
- `split_payload(raw_text: str) -> tuple[str, str | None]`:
  - Procura a primeira linha exatamente igual a `---PAYLOAD---` (suportando `\n` e `\r\n`).
  - Retorna `(header_line, payload_or_none)`.
  - Se houver múltiplas linhas antes de `---PAYLOAD---` (não vazias), levanta `ProtocolSyntaxError`.
  - Nunca aplica `.strip()` ao payload.
- `parse_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage`:
  - Divide cabeçalho e payload.
  - Valida prefixo `@1`.
  - Detecta se é requisição ou resposta com base nos campos presentes (não permite misturar chaves de requisição e resposta na mesma mensagem).
  - Valida ordem canônica, ausência de duplicatas, valores não vazios e códigos no `DictionaryRegistry`.
- `serialize_request(msg: RequestMessage, registry: DictionaryRegistry | None = None) -> str`:
  - Valida campos e monta `@1|...` na ordem canônica, anexando `\n---PAYLOAD---\n{payload}` quando `msg.payload is not None`.
- `serialize_response(msg: ResponseMessage) -> str`:
  - Valida status (`ok`, `err`, `ask`) e monta `@1|S:...|...`, anexando payload se presente.
- `validate_message(raw_text: str, registry: DictionaryRegistry | None = None) -> RequestMessage | ResponseMessage`:
  - Alias semântico de validação estrita (retorna a mensagem parseada ou levanta `CompactError`).

### 4.4 `encoder.py`
- `encode_request(...) -> str`:
  - Recebe parâmetros estruturados (`action`, `domain`, `target`, `focuses`, `restrictions`, `inputs`, `output`, `extra`, `payload`, `standalone`, `registry`).
  - Normaliza entradas separadas por vírgula (ex.: `"nb,nm"` -> `("nb", "nm")`), rejeitando itens vazios ou duplicados.
  - Em `standalone=False`: retorna `serialize_request(msg, registry)`.
  - Em `standalone=True`: retorna `encode_standalone(msg, registry)`.
- `encode_standalone(msg: RequestMessage, registry: DictionaryRegistry) -> str`:
  - Coleta apenas os pares `codigo=significado` presentes em `msg` na ordem: `A`, `T` (se mapeado no domínio), `F`, `R`, `O`.
  - Monta `P1;DICT[...];REQ[<header>]` e preserva `\n---PAYLOAD---\n<payload>` se `msg.payload is not None`.
- `read_payload_file(path: Path) -> str`:
  - Lê o arquivo em UTF-8 preservando quebras de linha exatas (`newline=""`).

### 4.5 `decoder.py`
- `decode_message(raw_text: str, registry: DictionaryRegistry | None = None) -> str`:
  - Valida e parseia via `protocol.parse_message`.
  - Despacha para `decode_request` ou `decode_response`.
- `decode_request(msg: RequestMessage, registry: DictionaryRegistry) -> str`:
  - Monta a frase determinística em português:
    1. Prefixo de domínio (se `D` presente): `[Domínio: <Nome>] `
    2. Ação capitalizada (`Refatorar`, `Corrigir`, etc.) + alvo (se `T` presente: ` <Alvo>`, resolvido pelo dicionário do domínio ou literal se sem domínio).
    3. Segmentos opcionais separados por ` | `:
       - `Foco: <f1, f2>` (se `F`)
       - `Restrições: <r1, r2>` (se `R`)
       - `Entrada: <i1, i2>` (se `I`)
       - `Saída: <o>` (se `O`)
       - `Extra: <x>` (se `X`)
    4. Finaliza com `.`.
    5. Se `msg.payload is not None`, anexa `\n---PAYLOAD---\n{msg.payload}`.
  - **Verificação com o exemplo do README:**
    - Entrada: `@1|D:g|A:r|T:gt|F:rs|R:nb,nm|O:code`
    - Saída: `[Domínio: Governança] Refatorar Gantt | Foco: responsividade | Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código.`
- `decode_response(msg: ResponseMessage) -> str`:
  - Mapeia status (`ok` -> `Sucesso`, `err` -> `Erro`, `ask` -> `Dúvida/Confirmação`).
  - Monta saída determinística com `Status`, `Alterações` (`C`), `Resumo` (`M`), `Alertas` (`W`), preservando `---PAYLOAD---` se presente.

### 4.6 `tokenizer.py`
```python
MIN_PERCENT_SAVINGS = 15.0
MIN_TOKEN_SAVINGS = 5

@dataclass(frozen=True)
class TokenReport:
    original_text: str
    compact_text: str
    original_tokens: int
    compact_tokens: int
    saved_tokens: int
    saved_percent: float
    recommended: bool
    backend: str  # "tiktoken (cl100k_base)" ou "offline-estimator"
```
- **Backend primário:** tenta importar `tiktoken` e usar `cl100k_base` (ou `o200k_base` se configurado).
- **Fallback offline calibrado:** quando `tiktoken` não estiver instalado, aplica um tokenizador heurístico determinístico baseado em regex de fronteiras de palavras/números/pontuação/espaços + quebra de palavras longas (> 6 caracteres em português, aproximando subwords BPE) e contagem explícita de pontuação estrutural (`|`, `:`, `,`, `[`, `]`, `;`), evitando subestimar o custo real de símbolos.
- `evaluate_compact_message(raw_text: str, registry: DictionaryRegistry | None = None) -> TokenReport`:
  - Separa cabeçalho e payload (avalia a economia sobre o cabeçalho compactado vs cabeçalho expandido pelo `decoder`, pois o payload permanece idêntico em ambos os lados).
  - Calcula `recommended = (saved_percent >= 15.0) and (saved_tokens >= 5)`.

### 4.7 `prompts/bootstrap.txt` e `bootstrap`
- `prompts/bootstrap.txt` contém o template estruturado com placeholders claros (ex.: `{{BASE_DICTIONARY}}`, `{{DOMAIN_SECTION}}`) para manter o texto legível como arquivo estático e dinâmico via CLI.
- `python main.py bootstrap [--domain <cod>]` lê o template, injeta as tabelas do dicionário base e (se solicitado) do domínio selecionado, e imprime em `stdout`.

### 4.8 Interface CLI (`main.py`)
- Construída com `argparse` e subparsers (`encode`, `decode`, `validate`, `tokens`, `bootstrap`, `test`).
- Para `decode`, `validate` e `tokens`, aceitar a mensagem como argumento posicional ou via `stdin` (quando o argumento for `-` ou omitido em pipe), facilitando o uso com mensagens contendo `---PAYLOAD---`.
- Subcomando `test` executa `unittest.defaultTestLoader.discover("tests")` via `TextTestRunner(verbosity=2)` e retorna código `0` se passar ou `1` se falhar.

---

## 5. Decisões de Extensibilidade (v0.2+)

- **Múltiplos domínios (`D:g+fe`):** na v0.1, `D` aceita um único código de domínio e rejeita `+` com erro claro. A estrutura de `DictionaryRegistry` já indexa domínios por código em um `dict[str, DomainDictionary]`, facilitando a composição de múltiplos domínios na v0.2 sem refatorar o formato dos JSONs.
- **Standalone vs Sessão:** a separação entre `protocol.py` (formato `@1`) e `encoder.py` (empacotamento `P1;DICT[...];REQ[...]`) permite evoluir modos de empacotamento sem afetar a gramática central.
