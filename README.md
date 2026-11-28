# ai-compact

Ferramenta CLI local e offline para codificação e decodificação determinística de uma **linguagem compacta de tokens de propósito geral** (protocolo **`@1`**) para modelos de linguagem (LLMs), projetada para reduzir o consumo de tokens em sessões recorrentes de **qualquer área** sem comprometer a clareza nem alterar o conteúdo anexado.

---

## Sumário

- [Por que o ai-compact existe?](#por-que-o-ai-compact-existe)
- [Como funciona](#como-funciona)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Especificação do Protocolo (`@1`)](#especificação-do-protocolo-1)
- [Dicionário Base e Domínios Plugáveis](#dicionário-base-e-domínios-plugáveis)
- [Uso via Terminal (CLI)](#uso-via-terminal-cli)
- [Modos de Comunicação com a IA](#modos-de-comunicação-com-a-ia)
- [Avaliação Real de Tokens](#avaliação-real-de-tokens)
- [Testes Automatizados](#testes-automatizados)
- [Roadmap](#roadmap)

---

## Por que o ai-compact existe?

Instruções repetitivas enviadas a LLMs — seja para resumir relatórios, revisar contratos, analisar planilhas, traduzir textos ou refatorar código — consomem dezenas de tokens a cada turno.

No entanto, **comprimir texto visualmente não garante economia real de tokens**: códigos aleatórios ou símbolos excessivos podem custar mais caro no tokenizador do modelo do que palavras comuns. O `ai-compact` resolve isso atuando como um **compilador determinístico de propósito geral** que:

1. Converte qualquer intenção estruturada em um protocolo compacto, versionado, reversível e agnóstico de domínio (`@1`).
2. Aceita tanto códigos de dicionários plugáveis quanto **literais explícitos entre aspas** (`"..."`), servindo para qualquer assunto desde que a gramática seja respeitada.
3. Preserva integralmente qualquer conteúdo anexado (documentos, tabelas, CSV, JSON, e-mails, código-fonte, logs) isolado em um bloco `---PAYLOAD---`.
4. Mede a quantidade estimada/real de tokens antes de recomendar o uso da compactação.

---

## Como funciona

```text
Solicitação estruturada -> Encoder -> Mensagem compactada (@1) -> IA
IA -> Resposta compactada (@1) -> Decoder -> Português estruturado
```

---

## Estrutura do Projeto

```text
ai-compact/
├── AGENTS.md                # Diretrizes para agentes de IA
├── .specs/                  # Especificações (requirements.md, design.md, tasks.md)
├── main.py                  # Interface de linha de comando (CLI)
├── protocol.py              # Gramática geral, parser, serializador e validador do protocolo @1
├── encoder.py               # Codificador estruturado e gerador de pacotes autônomos
├── decoder.py               # Expansor determinístico de @1 para português legível
├── tokenizer.py             # Contagem de tokens e cálculo de economia
├── dictionaries/
│   ├── base.json            # Vocabulário universal de propósito geral (ações, focos, restrições, saídas)
│   └── governanca.json      # Exemplo de vocabulário de domínio plugável
├── prompts/
│   └── bootstrap.txt        # Instrução inicial para sessões com IA sem contexto prévio
└── tests/
    ├── test_protocol.py
    ├── test_encoder.py
    ├── test_decoder.py
    └── test_tokenizer.py
```

---

## Especificação do Protocolo (`@1`)

### Sintaxe e Ordem Canônica

Toda mensagem segue estritamente a ordem canônica dos campos (campos não utilizados são omitidos):

```text
@1|D:<dominio>|A:<acao>|T:<alvo>|F:<foco>|R:<restricoes>|I:<entrada>|O:<saida>|X:<extra>
---PAYLOAD---
<qualquer conteúdo preservado integralmente: texto, dados, JSON, CSV, código, etc.>
```

| Campo | Significado                                   | Obrigatório | Exemplo                              |
| :---- | :-------------------------------------------- | :---------: | :----------------------------------- |
| `@1`  | Versão do protocolo                           |     Sim     | `@1`                                 |
| `D`   | Domínio ou contexto plugável (opcional)       |     Não     | `D:g`                                |
| `A`   | Ação principal (código ou `"literal"`)        |     Sim     | `A:r` ou `A:"traduzir para inglês"`  |
| `T`   | Alvo ou assunto (código, livre ou `"literal"`)|     Não     | `T:"Relatório Q4"` ou `T:gt`         |
| `F`   | Foco ou critérios                             |     Não     | `F:cl,cn`                            |
| `R`   | Restrições invioláveis                        |     Não     | `R:nf,st` ou `R:"máx 3 parágrafos"`  |
| `I`   | Entradas ou referências                       |     Não     | `I:contrato.pdf`                     |
| `O`   | Formato esperado da saída                     |     Não     | `O:list`, `O:tbl`, `O:json`, `O:code`|
| `X`   | Metadado adicional curto                      |     Não     | `X:v2`                               |

> **Regra de propósito geral:** códigos sem aspas são validados com *fail-fast* contra os dicionários carregados (`base.json` + domínio opcional); literais entre aspas duplas (`"..."`) são sempre aceitos pela gramática geral (suportando `\"`, `\\`, pipes e vírgulas internos) e expandidos literalmente.

### Exemplos Práticos

**1. Uso geral (sem domínio específico):**

```text
@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list
```

Expansão determinística:

> `Resumir Relatório trimestral | Foco: clareza, concisão | Restrições: não inventar fatos | Saída: retornar em lista de tópicos.`

**2. Uso com domínio plugável (`dictionaries/governanca.json`):**

```text
@1|D:g|A:rf|T:gt|F:rs|R:nb,nm|O:code
```

Expansão determinística:

> `[Domínio: Governança] Refatorar Gantt | Foco: responsividade | Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código.`

### Protocolo de Resposta da IA

A IA também pode retornar metadados compactos separados do conteúdo principal:

```text
@1|S:ok|C:3|M:resumo,riscos,proximos_passos|W:0
---PAYLOAD---
// conteúdo completo retornado pela IA
```

* `S`: status (`ok`, `err`, `ask`)
* `C`: itens afetados ou quantidade (seções, arquivos, registros, etc.)
* `M`: resumo curto do resultado ou mudanças realizadas
* `W`: alertas (`0` para nenhum)

---

## Dicionário Base e Domínios Plugáveis

### Vocabulário Universal (`dictionaries/base.json`)

**Ações (`A`):** `a` (analisar), `c` (corrigir), `g` (gerar), `r` (resumir), `w` (reescrever), `e` (explicar), `p` (planejar), `t` (traduzir), `v` (validar), `d` (documentar), `cp` (comparar), `ex` (extrair).

**Focos (`F`):** `cl` (clareza), `pr` (precisão), `cn` (concisão), `es` (estrutura), `pf` (eficiência), `sc` (segurança), `ac` (acessibilidade), `cr` (criatividade), `tc` (rigor técnico).

**Restrições (`R`):** `nf` (não inventar fatos), `ns` (não alterar sentido original), `mi` (realizar a menor alteração possível), `st` (manter tom formal), `sp` (usar linguagem simples), `ne` (não adicionar elementos externos).

**Formatos de Saída (`O`):** `raw` (retornar somente o resultado), `full` (retornar resposta completa), `list` (retornar em lista de tópicos), `tbl` (retornar em tabela), `json` (retornar em JSON), `diff` (retornar somente as alterações), `step` (retornar passo a passo), `code` (retornar somente o código).

### Domínios Plugáveis (`dictionaries/<dominio>.json`)

Qualquer área pode adicionar seu próprio arquivo JSON em `dictionaries/` definindo `code`, `name`, `targets` e extensões opcionais de `actions`, `focuses`, `restrictions` e `outputs` — sem alterar código Python. O repositório inclui `dictionaries/governanca.json` (`D:g`) como exemplo de domínio plugável.

---

## Uso via Terminal (CLI)

Requer **Python 3.10+** (sem dependências obrigatórias externas na v0.1).

```bash
# Codificar uma instrução de propósito geral
python main.py encode -a r -t '"Relatório trimestral"' -f cl,cn -r nf -o list

# Codificar com domínio plugável (ex.: Governança)
python main.py encode -d g -a rf -t gt -f rs -r nb,nm -o code

# Codificar anexando qualquer arquivo como payload isolado
python main.py encode -a a -t '"Contrato 2026"' -f pr -r nf -o list --payload-file docs/contrato.txt

# Gerar pacote autônomo (para conversa nova sem bootstrap prévio)
python main.py encode -a r -t '"Relatório Q4"' -f cl -r nf -o list --standalone

# Decodificar uma mensagem @1 para português legível
python main.py decode '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'

# Validar sintaxe, versão, ordem canônica e códigos do dicionário
python main.py validate '@1|A:r|T:"Relatório trimestral"|F:cl,cn'

# Comparar custo em tokens e verificar se a compactação compensa
python main.py tokens '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'

# Exibir o prompt de inicialização de sessão (uso geral ou com domínio)
python main.py bootstrap
python main.py bootstrap --domain g
```

---

## Modos de Comunicação com a IA

### 1. Modo Sessão (Recomendado para conversas longas)

No primeiro turno da conversa, envia-se a saída de `python main.py bootstrap` (com ou sem `--domain <cod>`). Nas mensagens seguintes, envia-se apenas o comando compactado:

```text
@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list
```

### 2. Modo Autônomo (`--standalone`)

Para consultas pontuais em uma conversa nova sem contexto prévio, o codificador embute **apenas** os códigos de dicionário utilizados naquela instrução:

```text
P1;DICT[r=resumir;cl=clareza;nf=não inventar fatos;list=retornar em lista de tópicos];REQ[@1|A:r|T:"Relatório Q4"|F:cl|R:nf|O:list]
```

---

## Avaliação Real de Tokens

O módulo `tokenizer.py` utiliza `tiktoken` (quando instalado) ou um estimador offline calibrado para comparar o custo real da instrução:

```text
economia = tokens_originais - tokens_codificados
```

A compactação só é recomendada quando:

* A economia percentual for **$\ge 15\%$**; e
* O ganho absoluto for de **pelo menos $5$ tokens**.

Caso contrário, o CLI alerta que o envio em português direto é mais vantajoso.

---

## Testes Automatizados

Execute toda a suíte de regressão automatizada (ida e volta, ordem canônica, literais `"..."`, falha rápida em códigos desconhecidos e isolamento de payload):

```bash
python main.py test
# ou
python -m unittest discover -s tests -v
```

---

## Roadmap

- [X] Especificação da gramática geral `@1` e regras de validação
- [X] **v0.1 (MVP):** Dicionário base universal + domínios plugáveis, parser/validador, `encode`, `decode`, `tokens`, `bootstrap` e testes de regressão
- [ ] **v0.2:** Suporte a múltiplos domínios combinados (ex.: `D:g+fin`) e histórico local de auditoria
- [ ] **v0.3:** Interface web local leve com contador de tokens em tempo real e cópia rápida
