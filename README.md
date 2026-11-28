# ai-compact

Ferramenta CLI local e offline para codificação e decodificação determinística de instruções estruturadas para modelos de linguagem (LLMs), projetada para reduzir o consumo de tokens em sessões recorrentes sem comprometer a clareza técnica ou modificar código-fonte.

---

## Sumário

- [Por que o ai-compact existe?](#por-que-o-ai-compact-existe)
- [Como funciona](#como-funciona)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Especificação do Protocolo (`@1`)](#especificação-do-protocolo-1)
- [Dicionário Inicial](#dicionário-inicial)
- [Uso via Terminal (CLI)](#uso-via-terminal-cli)
- [Modos de Comunicação com a IA](#modos-de-comunicação-com-a-ia)
- [Avaliação Real de Tokens](#avaliação-real-de-tokens)
- [Testes Automatizados](#testes-automatizados)
- [Roadmap](#roadmap)

---

## Por que o ai-compact existe?

Instruções repetitivas de engenharia de software (como *"Refatore o componente X com foco em responsividade, sem quebrar comportamento nem alterar o visual, retornando apenas o código"*) consomem dezenas de tokens a cada interação.

No entanto, **comprimir texto visualmente não garante economia real de tokens**: códigos aleatórios ou símbolos excessivos podem custar mais caro no tokenizador do modelo do que palavras comuns. O `ai-compact` resolve isso atuando como um **compilador determinístico de comandos estruturados** que:

1. Converte intenções estruturadas em um protocolo compacto, versionado e reversível (`@1`).
2. Preserva integralmente o conteúdo técnico (código-fonte, logs, arquivos) isolado em um bloco `---PAYLOAD---`.
3. Mede a quantidade estimada/real de tokens antes de recomendar o uso da compactação.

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
├── main.py                  # Interface de linha de comando (CLI)
├── protocol.py              # Gramática, parser, serializador e validador do protocolo @1
├── encoder.py               # Codificador estruturado e gerador de pacotes autônomos
├── decoder.py               # Expansor determinístico de @1 para português legível
├── tokenizer.py             # Contagem de tokens e cálculo de economia
├── dictionaries/
│   ├── base.json            # Vocabulário global (ações, focos, restrições, saídas)
│   └── governanca.json      # Vocabulário específico de domínio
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
<código-fonte ou dados técnicos preservados integralmente>
```

| Campo  | Significado                        | Obrigatório | Exemplo      |
| :----- | :--------------------------------- | :----------: | :----------- |
| `@1` | Versão do protocolo               |     Sim     | `@1`       |
| `D`  | Domínio ou contexto               |     Não     | `D:g`      |
| `A`  | Ação principal                   |     Sim     | `A:r`      |
| `T`  | Alvo (módulo, tela, arquivo)      |     Não     | `T:gt`     |
| `F`  | Foco técnico                      |     Não     | `F:rs,pf`  |
| `R`  | Restrições invioláveis          |     Não     | `R:nb,nm`  |
| `I`  | Entrada ou arquivos de referência |     Não     | `I:gt.tsx` |
| `O`  | Formato esperado da saída         |     Não     | `O:code`   |
| `X`  | Metadado adicional curto           |     Não     | `X:v2`     |

### Exemplo Prático

**Mensagem compactada:**

```text
@1|D:g|A:r|T:gt|F:rs|R:nb,nm|O:code
```

**Expansão determinística:**

> `[Domínio: Governança] Refatorar Gantt | Foco: responsividade | Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código.`

### Protocolo de Resposta da IA

A IA também pode retornar metadados compactos separados do conteúdo técnico:

```text
@1|S:ok|C:gt.css,gt.tsx|M:bp,grid,overflow|W:0
---PAYLOAD---
// código-fonte completo aqui
```

* `S`: status (`ok`, `err`, `ask`)
* `C`: arquivos alterados ou quantidade
* `M`: resumo das mudanças realizadas
* `W`: alertas (`0` para nenhum)

---

## Dicionário Inicial

### Ações (`A`)

| Código | Significado | Código | Significado |
| :------ | :---------- | :------ | :---------- |
| `a`   | analisar    | `s`   | especificar |
| `r`   | refatorar   | `d`   | documentar  |
| `c`   | corrigir    | `e`   | explicar    |
| `i`   | implementar | `p`   | planejar    |
| `t`   | testar      |         |             |

### Focos (`F`)

| Código | Significado              | Código | Significado    |
| :------ | :----------------------- | :------ | :------------- |
| `ar`  | arquitetura              | `sc`  | segurança     |
| `rs`  | responsividade           | `ac`  | acessibilidade |
| `pf`  | performance              | `in`  | integração   |
| `ux`  | experiência do usuário |         |                |

### Restrições (`R`)

| Código | Significado                            |
| :------ | :------------------------------------- |
| `nb`  | não quebrar comportamento             |
| `nm`  | não mudar visual                      |
| `mi`  | realizar a menor alteração possível |
| `bt`  | manter compatibilidade com o beta      |
| `ne`  | não adicionar dependências           |

### Formatos de Saída (`O`)

| Código  | Significado                      |
| :------- | :------------------------------- |
| `raw`  | retornar somente o resultado     |
| `full` | retornar resposta completa       |
| `code` | retornar somente o código       |
| `diff` | retornar somente as alterações |
| `step` | retornar passo a passo           |

### Alvos de Exemplo — Domínio Governança (`D:g`)

`gt` (Gantt), `v3` (Visão 360), `kb` (Kanban), `hm` (Home), `sb` (Sidebar), `pj` (Projetos), `et` (Entregas), `at` (Atividades), `sv` (Services), `mp` (Mappers), `tp` (Types), `api` (API).

---

## Uso via Terminal (CLI)

Requer **Python 3.10+** (sem dependências obrigatórias externas na v0.1).

```bash
# Codificar uma instrução estruturada
python main.py encode -d g -a r -t gt -f rs -r nb,nm -o code

# Codificar anexando um arquivo como payload isolado
python main.py encode -d g -a c -t gt -f rs --payload-file src/Gantt.tsx

# Gerar pacote autônomo (para conversa nova sem bootstrap prévio)
python main.py encode -d g -a r -t gt -f rs -r nm --standalone

# Decodificar uma mensagem @1 para português legível
python main.py decode "@1|D:g|A:r|T:gt|F:rs|R:nm|O:code"

# Validar sintaxe, versão, ordem canônica e códigos do dicionário
python main.py validate "@1|D:g|A:r|T:gt"

# Comparar custo em tokens e verificar se a compactação compensa
python main.py tokens "@1|D:g|A:r|T:gt|F:rs|R:nb,nm|O:code"

# Exibir o prompt de inicialização de sessão (bootstrap)
python main.py bootstrap --domain g
```

---

## Modos de Comunicação com a IA

### 1. Modo Sessão (Recomendado para conversas longas)

No primeiro turno da conversa, envia-se o conteúdo de `prompts/bootstrap.txt` contendo as regras do protocolo `@1` e o dicionário do domínio. Nas mensagens seguintes, envia-se apenas o comando compactado:

```text
@1|D:g|A:r|T:gt|F:rs|R:nb,nm|O:code
```

### 2. Modo Autônomo (`--standalone`)

Para consultas pontuais em uma conversa nova sem contexto prévio, o codificador embute **apenas** os códigos utilizados naquela instrução:

```text
P1;DICT[r=refatorar;gt=Gantt;rs=responsividade;nm=não mudar visual];REQ[@1|D:g|A:r|T:gt|F:rs|R:nm]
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

Execute toda a suíte de validação (ida e volta, ordem canônica, falha rápida em códigos desconhecidos e isolamento de payload):

```bash
python main.py test
# ou
python -m unittest discover -s tests
```

---

## Roadmap

- [X] Especificação do protocolo `@1` e regras de validação
- [ ] **v0.1 (MVP):** Dicionários JSON, parser/validador, `encode`, `decode`, `tokens`, `bootstrap` e testes unitários
- [ ] **v0.2:** Suporte a múltiplos domínios combinados (ex.: `D:g+fe`) e histórico local de auditoria
- [ ] **v0.3:** Interface web local leve com contador de tokens em tempo real e cópia rápida
