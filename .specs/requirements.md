# Requisitos — `ai-compact` (v0.1 MVP)

## 1. Visão Geral e Objetivo

O `ai-compact` é uma ferramenta CLI local e offline que implementa uma **linguagem compacta de tokens de propósito geral** (protocolo `@1`) para codificar e decodificar deterministicamente instruções estruturadas para LLMs.

A linguagem deve servir para **qualquer domínio ou finalidade** (redação, pesquisa, negócios, finanças, jurídico, educação, análise de dados, engenharia de software, automação, etc.), desde que a mensagem seja representada corretamente conforme a **gramática formal** do protocolo `@1`. O conteúdo de trabalho anexado (texto, dados, tabelas, documentos, código, logs) permanece isolado e intacto em `---PAYLOAD---`, e a ferramenta mede objetivamente se a compactação traz ganho real de tokens.

---

## 2. Escopo

### 2.1 Incluído na v0.1 (MVP)
- Gramática formal de propósito geral do protocolo `@1` (requisição, resposta, literais explícitos `"..."` e bloco `---PAYLOAD---`).
- Dicionário base universal (`dictionaries/base.json`) + suporte a dicionários de domínio plugáveis (`dictionaries/<dominio>.json`, com `governanca.json` como exemplo de domínio).
- Parser, serializador e validador estrito agnóstico de domínio (`protocol.py`).
- Codificador em modo sessão e modo autônomo `--standalone` (`encoder.py`).
- Decodificador determinístico para português legível (`decoder.py`).
- Avaliador de tokens com `tiktoken` opcional e estimador offline calibrado (`tokenizer.py`).
- Prompt de inicialização de sessão (`prompts/bootstrap.txt` e comando `bootstrap`).
- Interface CLI (`main.py`) com os comandos `encode`, `decode`, `validate`, `tokens`, `bootstrap` e `test`.
- Suíte completa de testes de regressão automatizados com `unittest` (`tests/`).

### 2.2 Fora de Escopo na v0.1 (Roadmap Futuro)
- **v0.2:** Múltiplos domínios combinados (ex.: `D:g+fin`) e histórico local de auditoria.
- **v0.3:** Interface web local com contador de tokens em tempo real e cópia rápida.

---

## 3. Requisitos Funcionais

### RF-01 — Gramática Geral do Protocolo `@1` (Requisição e Resposta)
O sistema deve suportar e validar mensagens no protocolo `@1` com separador `|` (fora de aspas) e pares `CHAVE:VALOR`.

- **Requisição (`@1`):**
  - Ordem canônica obrigatória: `@1|D:<dominio>|A:<acao>|T:<alvo>|F:<foco>|R:<restricoes>|I:<entrada>|O:<saida>|X:<extra>`.
  - Campos obrigatórios: versão `@1` e ação `A`.
  - Campos opcionais: `D`, `T`, `F`, `R`, `I`, `O`, `X` (devem ser omitidos quando vazios).
  - Campos multivalorados (`F`, `R`, `I`) aceitam listas separadas por vírgula (fora de aspas) sem itens vazios nem duplicados.
- **Resposta da IA (`@1`):**
  - Ordem canônica obrigatória: `@1|S:<status>|C:<itens>|M:<resumo>|W:<alertas>`.
  - Campos obrigatórios: versão `@1` e status `S` (`ok`, `err` ou `ask`).
  - Campos opcionais: `C` (itens afetados ou quantidade), `M` (resumo curto do resultado/mudanças), `W` (alertas; `0` para nenhum).
- **Códigos vs Literais Explícitos (`"..."`):**
  - Qualquer campo semântico (`A`, `T`, `F`, `R`, `O`) aceita **códigos de dicionário** (ex.: `A:r`, `F:cl,cn`) **ou literais explícitos entre aspas duplas** (ex.: `A:"traduzir para espanhol"`, `T:"Contrato 2026"`, `R:"máximo 3 parágrafos"`), com escape `\"` e `\\`.
  - Quando `D` não é informado, `T` também aceita identificadores simples sem aspas como alvo livre (ex.: `T:relatorio_q4`).
  - Campos livres (`I`, `X`, `C`, `M`, `W`) aceitam valores livres (com ou sem aspas).

**Critérios de Aceitação:**
- Qualquer instrução de qualquer área que respeite a gramática é aceita, codificada, validada e decodificada deterministicamente.
- Mensagens com versão diferente de `@1`, campos fora da ordem canônica, chaves desconhecidas/duplicadas, valores vazios ou aspas não fechadas são rejeitadas (*fail-fast*).
- Pipes `|` e vírgulas `,` dentro de literais `"..."` não quebram o parsing dos campos nem das listas.

---

### RF-02 — Isolamento Integral de `---PAYLOAD---`
O sistema deve suportar qualquer conteúdo anexado à mensagem após uma linha contendo exatamente `---PAYLOAD---` (texto corrido, artigo, contrato, CSV, JSON, código-fonte, log, etc.).

**Critérios de Aceitação:**
- O cabeçalho `@1|...` é processado apenas na primeira linha (antes de `---PAYLOAD---`).
- Todo o conteúdo após a primeira linha `---PAYLOAD---` é preservado **byte a byte** (incluindo pipes `|`, aspas `"`, quebras de linha, espaços finais e ocorrências literais de `---PAYLOAD---` no conteúdo).
- `encode`, `decode` e `validate` nunca modificam o conteúdo do payload.

---

### RF-03 — Dicionários JSON Plugáveis (Propósito Geral + Domínios)
O núcleo do protocolo não deve embutir vocabulário fixo; todo vocabulário é carregado de `dictionaries/`:

- `dictionaries/base.json` (vocabulário universal de propósito geral):
  - `actions` (`A`): `a` (analisar), `c` (corrigir), `g` (gerar), `r` (resumir), `w` (reescrever), `e` (explicar), `p` (planejar), `t` (traduzir), `v` (validar), `d` (documentar), `cp` (comparar), `ex` (extrair).
  - `focuses` (`F`): `cl` (clareza), `pr` (precisão), `cn` (concisão), `es` (estrutura), `pf` (eficiência), `sc` (segurança), `ac` (acessibilidade), `cr` (criatividade), `tc` (rigor técnico).
  - `restrictions` (`R`): `nf` (não inventar fatos), `ns` (não alterar sentido original), `mi` (realizar a menor alteração possível), `st` (manter tom formal), `sp` (usar linguagem simples), `ne` (não adicionar elementos externos).
  - `outputs` (`O`): `raw` (retornar somente o resultado), `full` (retornar resposta completa), `list` (retornar em lista de tópicos), `tbl` (retornar em tabela), `json` (retornar em JSON), `diff` (retornar somente as alterações), `step` (retornar passo a passo), `code` (retornar somente o código).
- `dictionaries/<dominio>.json` (extensões opcionais para qualquer área):
  - Define `code` (código de `D`), `name` (nome legível do domínio) e `targets` (`T`).
  - Pode opcionalmente estender ou especializar `actions` (`A`), `focuses` (`F`), `restrictions` (`R`) e `outputs` (`O`) para aquele domínio sem alterar `base.json` nem o código Python.
  - `dictionaries/governanca.json` é fornecido como exemplo funcional de domínio plugável (`D:g`, alvos `gt`, `v3`, `kb`, etc., mais extensões opcionais como `rf` refatorar, `rs` responsividade, `nb` não quebrar comportamento, `nm` não mudar visual).

**Critérios de Aceitação:**
- Códigos não-citados desconhecidos em `A`, `F`, `R`, `O`, domínio `D` inexistente, ou `T` não-citado desconhecido quando `D` está ativo falham imediatamente (*fail-fast*) com erro descritivo.
- Criar um novo arquivo `dictionaries/<qualquer_area>.json` torna o novo domínio e seus códigos imediatamente utilizáveis sem modificar código Python.
- Resolução de códigos em um domínio ativo consulta primeiro o dicionário do domínio e depois `base.json`.

---

### RF-04 — Codificador (`encoder.py`)
O sistema deve gerar mensagens `@1` válidas a partir de parâmetros estruturados:

1. **Modo Sessão (padrão):** gera o cabeçalho `@1|...` na ordem canônica, omitindo campos não informados, e anexa `---PAYLOAD---` + conteúdo quando `--payload-file` (ou payload textual) for fornecido.
2. **Modo Autônomo (`--standalone`):** gera um pacote autocontido no formato:
   ```text
   P1;DICT[r=resumir;cl=clareza;nf=não inventar fatos;list=retornar em lista de tópicos];REQ[@1|A:r|T:"Relatório Q4"|F:cl|R:nf|O:list]
   ```
   embutindo em `DICT[...]` **apenas** os códigos de dicionário efetivamente utilizados na requisição (literais `"..."` não precisam entrar em `DICT[...]`, pois já são autoexplicativos). Se nenhum código de dicionário for usado (mensagem 100% literal), `DICT[]` é omitido ou vazio de forma determinística (`P1;REQ[...]`).

**Critérios de Aceitação:**
- Todos os parâmetros passam por validação gramatical e semântica antes da serialização.
- O bloco `DICT[...]` do modo `--standalone` nunca contém códigos não utilizados naquela requisição.
- Quando `--payload-file` aponta para um arquivo inexistente, o comando falha com mensagem clara.

---

### RF-05 — Decodificador Determinístico (`decoder.py`)
O sistema deve expandir mensagens `@1` válidas para português legível de forma 100% determinística, funcionando tanto com códigos de dicionário quanto com literais `"..."` e qualquer domínio plugável.

- **Exemplo geral (sem domínio):**
  - Entrada: `@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list`
  - Saída: `Resumir Relatório trimestral | Foco: clareza, concisão | Restrições: não inventar fatos | Saída: retornar em lista de tópicos.`
- **Exemplo com domínio plugável (`D:g`):**
  - Entrada: `@1|D:g|A:rf|T:gt|F:rs|R:nb,nm|O:code`
  - Saída: `[Domínio: Governança] Refatorar Gantt | Foco: responsividade | Restrições: não quebrar comportamento, não mudar visual | Saída: retornar somente o código.`
- **Resposta da IA:**
  - Entrada: `@1|S:ok|C:3|M:resumo,riscos,acoes|W:0`
  - Saída estruturada em português legível apresentando status, itens afetados, resumo e alertas.
- Se houver `---PAYLOAD---`, o decoder preserva e exibe o bloco de payload intacto separado do texto expandido.

**Critérios de Aceitação:**
- Campos ausentes não geram rótulos vazios.
- Literais `"..."` são expandidos sem as aspas delimitadoras e com escapes resolvidos.
- O decoder rejeita mensagens inválidas antes de tentar expandir.

---

### RF-06 — Avaliação de Tokens (`tokenizer.py`)
O sistema deve comparar o custo em tokens entre a versão expandida em português (original) e a versão compactada (`@1`).

- Deve usar `tiktoken` quando instalado no ambiente Python; caso contrário, usar estimador offline calibrado e determinístico.
- Fórmula: `economia = tokens_originais - tokens_codificados` e `percentual = (economia / tokens_originais) * 100` (tratando `tokens_originais == 0` com segurança).
- Regra de recomendação:
  - Recomendar compactação **somente** se `percentual >= 15%` **E** `economia >= 5` tokens.
  - Caso contrário, exibir alerta informando que o envio em português direto é mais vantajoso.

**Critérios de Aceitação:**
- O comando `tokens` exibe tokens originais, tokens compactados, economia absoluta, economia percentual, motor usado e veredito (`recomendado` vs `alerta`).
- A avaliação considera o cabeçalho compactado vs cabeçalho expandido (pois o payload permanece inalterado em ambos os lados).

---

### RF-07 — Bootstrap de Sessão (`prompts/bootstrap.txt` e `bootstrap`)
O sistema deve fornecer um prompt inicial agnóstico de domínio pronto para colar no primeiro turno de qualquer conversa com IA, explicando:
- A gramática geral do protocolo `@1` (ordem canônica, campos, uso de literais `"..."`, `---PAYLOAD---`).
- O protocolo de resposta da IA (`S`, `C`, `M`, `W`).
- O dicionário base universal (`A`, `F`, `R`, `O`) e, quando `--domain <cod>` for informado, o dicionário do domínio selecionado (alvos e eventuais extensões de `A`, `F`, `R`, `O`).

**Critérios de Aceitação:**
- `python main.py bootstrap` gera o prompt de propósito geral com o dicionário base.
- `python main.py bootstrap --domain <cod>` inclui o domínio especificado.
- `python main.py bootstrap --domain inexistente` falha rapidamente com erro claro.

---

### RF-08 — Interface CLI (`main.py`)
O sistema deve expor os subcomandos `encode`, `decode`, `validate`, `tokens`, `bootstrap` e `test`, aceitando argumentos posicionais ou `stdin` quando aplicável, com exit codes padronizados (`0` sucesso, `1` erro de domínio/validação/arquivo/teste, `2` erro de argumento CLI) e separação limpa entre `stdout` e `stderr`.

---

### RF-09 — Suíte de Testes de Regressão Automatizados
A pasta `tests/` deve conter `test_protocol.py`, `test_encoder.py`, `test_decoder.py` e `test_tokenizer.py` executáveis via `python main.py test` e `python -m unittest discover -s tests`.

---

## 4. Requisitos Não-Funcionais

- **RNF-01 (Propósito geral):** nenhum vocabulário específico de área hardcoded no código-fonte.
- **RNF-02 (Compatibilidade):** Python 3.10 ou superior.
- **RNF-03 (Zero dependências obrigatórias):** rodar integralmente apenas com a biblioteca padrão do Python na v0.1 (`tiktoken` estritamente opcional).
- **RNF-04 (Execução offline):** nenhuma dependência de internet ou APIs externas.
- **RNF-05 (Determinismo):** saída 100% reprodutível entre execuções e sistemas operacionais (UTF-8 explícito).
- **RNF-06 (Fail-fast):** erros de sintaxe, ordem ou códigos não-citados desconhecidos nunca são ignorados silenciosamente.
- **RNF-07 (Extensibilidade):** adicionar novos domínios ou especializar vocabulários via `dictionaries/*.json` não exige alteração de código Python.
