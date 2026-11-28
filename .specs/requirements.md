# Requisitos — `ai-compact` (v0.1 MVP)

## 1. Visão Geral e Objetivo

O `ai-compact` é uma ferramenta CLI local e offline para codificar e decodificar deterministicamente instruções estruturadas para LLMs usando o protocolo `@1`. Seu objetivo é reduzir o gasto de tokens em instruções recorrentes de engenharia de software preservando integralmente o código-fonte ou dados técnicos enviados junto à mensagem e validando objetivamente se a compactação traz ganho real de tokens.

---

## 2. Escopo

### 2.1 Incluído na v0.1 (MVP)
- Especificação executável do protocolo `@1` (requisição, resposta e bloco `---PAYLOAD---`).
- Dicionários JSON (`dictionaries/base.json` e `dictionaries/governanca.json`).
- Parser, serializador e validador estrito (`protocol.py`).
- Codificador em modo sessão e modo autônomo `--standalone` (`encoder.py`).
- Decodificador determinístico para português legível (`decoder.py`).
- Avaliador de tokens com `tiktoken` opcional e estimador offline calibrado (`tokenizer.py`).
- Prompt de inicialização de sessão (`prompts/bootstrap.txt` e comando `bootstrap`).
- Interface CLI (`main.py`) com os comandos `encode`, `decode`, `validate`, `tokens`, `bootstrap` e `test`.
- Suíte completa de testes unitários com `unittest` (`tests/`).

### 2.2 Fora de Escopo na v0.1 (Roadmap Futuro)
- **v0.2:** Múltiplos domínios combinados (ex.: `D:g+fe`) e histórico local de auditoria.
- **v0.3:** Interface web local com contador de tokens em tempo real e cópia rápida.

---

## 3. Requisitos Funcionais

### RF-01 — Protocolo `@1` (Requisição e Resposta)
O sistema deve suportar e validar mensagens no protocolo `@1` com separador `|` e pares `CHAVE:VALOR`.

- **Requisição (`@1`):**
  - Ordem canônica obrigatória: `@1|D:<dominio>|A:<acao>|T:<alvo>|F:<foco>|R:<restricoes>|I:<entrada>|O:<saida>|X:<extra>`.
  - Campos obrigatórios: versão `@1` e ação `A`.
  - Campos opcionais: `D`, `T`, `F`, `R`, `I`, `O`, `X` (devem ser omitidos quando vazios).
  - Campos multivalorados (`F`, `R`, `I`) aceitam listas separadas por vírgula (ex.: `F:rs,pf`, `R:nb,nm`) sem itens vazios nem duplicados.
- **Resposta da IA (`@1`):**
  - Ordem canônica obrigatória: `@1|S:<status>|C:<arquivos>|M:<mudancas>|W:<alertas>`.
  - Campos obrigatórios: versão `@1` e status `S` (`ok`, `err` ou `ask`).
  - Campos opcionais: `C` (arquivos alterados ou quantidade), `M` (resumo curto das mudanças), `W` (alertas; `0` para nenhum).

**Critérios de Aceitação:**
- Mensagens com versão diferente de `@1` são rejeitadas.
- Mensagens com campos fora da ordem canônica são rejeitadas.
- Mensagens com chaves desconhecidas ou duplicadas são rejeitadas.
- Mensagens de requisição sem `A` ou de resposta sem `S` (ou com `S` inválido) são rejeitadas.

---

### RF-02 — Isolamento Integral de `---PAYLOAD---`
O sistema deve suportar conteúdo técnico arbitrário anexado à mensagem após uma linha contendo exatamente `---PAYLOAD---`.

**Critérios de Aceitação:**
- O cabeçalho `@1|...` é processado apenas na primeira linha (antes de `---PAYLOAD---`).
- Todo o texto após a primeira linha `---PAYLOAD---` é preservado integralmente (incluindo pipes `|`, dois-pontos `:`, novas linhas, espaços e até ocorrências literais de `---PAYLOAD---` dentro do código).
- `encode`, `decode` e `validate` nunca modificam o conteúdo do payload.

---

### RF-03 — Dicionários JSON e Validação Semântica
O sistema deve carregar vocabulários a partir da pasta `dictionaries/`:

- `dictionaries/base.json`:
  - `A` (ações): `a` (analisar), `r` (refatorar), `c` (corrigir), `i` (implementar), `t` (testar), `s` (especificar), `d` (documentar), `e` (explicar), `p` (planejar).
  - `F` (focos): `ar` (arquitetura), `rs` (responsividade), `pf` (performance), `ux` (experiência do usuário), `sc` (segurança), `ac` (acessibilidade), `in` (integração).
  - `R` (restrições): `nb` (não quebrar comportamento), `nm` (não mudar visual), `mi` (realizar a menor alteração possível), `bt` (manter compatibilidade com o beta), `ne` (não adicionar dependências).
  - `O` (saídas): `raw` (retornar somente o resultado), `full` (retornar resposta completa), `code` (retornar somente o código), `diff` (retornar somente as alterações), `step` (retornar passo a passo).
- `dictionaries/governanca.json`:
  - Domínio `g` (`Governança`).
  - Alvos (`T`): `gt` (Gantt), `v3` (Visão 360), `kb` (Kanban), `hm` (Home), `sb` (Sidebar), `pj` (Projetos), `et` (Entregas), `at` (Atividades), `sv` (Services), `mp` (Mappers), `tp` (Types), `api` (API).

**Critérios de Aceitação:**
- Códigos desconhecidos em `A`, `F`, `R`, `O` ou domínio `D` inexistente falham imediatamente (*fail-fast*) com erro descritivo.
- Quando `D` é informado e `T` é um código do domínio, `T` é validado contra o dicionário do domínio. Se `T` não constar no dicionário do domínio informado, a validação deve falhar imediatamente.
- Novos arquivos `dictionaries/<nome>.json` podem ser descobertos automaticamente pelo código do domínio definido no JSON, sem alterar o código Python.

---

### RF-04 — Codificador (`encoder.py`)
O sistema deve gerar mensagens `@1` válidas a partir de parâmetros estruturados:

1. **Modo Sessão (padrão):** gera o cabeçalho `@1|...` na ordem canônica, omitindo campos não informados, e anexa `---PAYLOAD---` + conteúdo quando `--payload-file` (ou payload textual) for fornecido.
2. **Modo Autônomo (`--standalone`):** gera um pacote autocontido no formato:
   ```text
   P1;DICT[r=refatorar;gt=Gantt;rs=responsividade;nm=não mudar visual];REQ[@1|D:g|A:r|T:gt|F:rs|R:nm]
   ```
   embutindo **apenas** os códigos efetivamente utilizados na requisição (preservando `---PAYLOAD---` abaixo, se houver).

**Critérios de Aceitação:**
- Todos os parâmetros passam por validação antes da serialização.
- O bloco `DICT[...]` do modo `--standalone` não contém códigos não utilizados naquela requisição.
- Quando `--payload-file` aponta para um arquivo inexistente, o comando falha com mensagem clara.

---

### RF-05 — Decodificador Determinístico (`decoder.py`)
O sistema deve expandir mensagens `@1` válidas para português legível de forma 100% determinística.

- **Exemplo canônico de requisição:**
  - Entrada: `@1|D:g|A:r|T:gt|F:rs|R:nb,nm|O:code`
  - Saída: `[Domínio: Governança] Refatorar Gantt | Foco: responsividade | Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código.`
- **Resposta da IA:**
  - Entrada: `@1|S:ok|C:gt.css,gt.tsx|M:bp,grid,overflow|W:0`
  - Saída estruturada em português legível apresentando status, arquivos/alterações, resumo das mudanças e alertas.
- Se houver `---PAYLOAD---`, o decoder deve preservar e exibir o bloco de payload intacto separado do texto expandido.

**Critérios de Aceitação:**
- A expansão do exemplo do `README.md` coincide exatamente com o texto esperado.
- Campos ausentes não geram rótulos vazios (ex.: sem `Foco:` quando `F` não foi enviado).
- O decoder rejeita mensagens inválidas antes de tentar expandir.

---

### RF-06 — Avaliação de Tokens (`tokenizer.py`)
O sistema deve comparar o custo em tokens entre a versão expandida em português (original) e a versão compactada (`@1`).

- Deve usar `tiktoken` quando instalado no ambiente Python.
- Quando `tiktoken` não estiver instalado, deve usar um estimador offline calibrado e determinístico, indicando claramente qual backend de contagem foi utilizado.
- Fórmula: `economia = tokens_originais - tokens_codificados` e `percentual = (economia / tokens_originais) * 100` (tratando `tokens_originais == 0` com segurança).
- Regra de recomendação:
  - Recomendar compactação **somente** se `percentual >= 15%` **E** `economia >= 5` tokens.
  - Caso contrário, exibir alerta informando que o envio em português direto é mais vantajoso.

**Critérios de Aceitação:**
- O comando `tokens` exibe tokens originais, tokens compactados, economia absoluta, economia percentual, motor usado (`tiktoken` ou `offline`) e veredito (`recomendado` vs `alerta`).
- A contagem do cabeçalho não mistura o payload (ou mede o impacto considerando que o payload é inalterado), evitando distorções na recomendação.

---

### RF-07 — Bootstrap de Sessão (`prompts/bootstrap.txt` e `bootstrap`)
O sistema deve fornecer um prompt inicial pronto para colar no primeiro turno de uma conversa com IA, explicando:
- As regras do protocolo `@1` (ordem canônica, campos, `---PAYLOAD---`).
- O protocolo de resposta da IA (`S`, `C`, `M`, `W`).
- O dicionário base (`A`, `F`, `R`, `O`) e, quando `--domain <cod>` for informado, o dicionário do domínio correspondente (ex.: `g` -> Governança).

**Critérios de Aceitação:**
- `python main.py bootstrap` gera o prompt com o dicionário base.
- `python main.py bootstrap --domain g` gera o prompt incluindo o domínio Governança e todos os seus alvos.
- `python main.py bootstrap --domain inexistente` falha rapidamente com erro claro.

---

### RF-08 — Interface CLI (`main.py`)
O sistema deve expor os seguintes subcomandos compatíveis com o `README.md`:

| Subcomando | Exemplo | Comportamento |
| :--- | :--- | :--- |
| `encode` | `python main.py encode -d g -a r -t gt -f rs -r nb,nm -o code` | Codifica requisição; aceita `-d`, `-a`, `-t`, `-f`, `-r`, `-i`, `-o`, `-x`, `--payload-file`, `--standalone`. |
| `decode` | `python main.py decode "@1\|D:g\|A:r\|T:gt\|F:rs\|R:nm\|O:code"` | Decodifica mensagem `@1` para português legível. |
| `validate` | `python main.py validate "@1\|D:g\|A:r\|T:gt"` | Valida sintaxe, versão, ordem canônica e dicionários. |
| `tokens` | `python main.py tokens "@1\|D:g\|A:r\|T:gt\|F:rs\|R:nb,nm\|O:code"` | Compara tokens e indica se a compactação compensa. |
| `bootstrap` | `python main.py bootstrap --domain g` | Exibe o prompt de inicialização de sessão. |
| `test` | `python main.py test` | Executa a suíte `unittest` em `tests/`. |

**Critérios de Aceitação:**
- Exit code `0` em sucesso; exit code `1` em erros de validação/domínio/arquivo/testes falhando; exit code `2` em argumentos CLI inválidos.
- Mensagens de erro vão para `stderr`; resultados úteis vão para `stdout` (permitindo piping/cópia limpa).

---

### RF-09 — Suíte de Testes Automatizados
A pasta `tests/` deve conter:
- `test_protocol.py`
- `test_encoder.py`
- `test_decoder.py`
- `test_tokenizer.py`

Todos executáveis tanto via `python main.py test` quanto via `python -m unittest discover -s tests`.

---

## 4. Requisitos Não-Funcionais

- **RNF-01 (Compatibilidade):** Python 3.10 ou superior.
- **RNF-02 (Zero dependências obrigatórias):** rodar integralmente apenas com a biblioteca padrão do Python na v0.1 (`tiktoken` estritamente opcional).
- **RNF-03 (Execução offline):** nenhuma dependência de internet ou APIs externas.
- **RNF-04 (Determinismo):** zero aleatoriedade; saída reprodutível entre execuções e sistemas operacionais (UTF-8 explícito na leitura/escrita de arquivos).
- **RNF-05 (Fail-fast):** erros de sintaxe, ordem ou vocabulário nunca devem ser ignorados ou auto-corrigidos silenciosamente.
- **RNF-06 (Extensibilidade):** adicionar novos domínios via arquivo JSON em `dictionaries/` não deve exigir alteração de código-fonte.
