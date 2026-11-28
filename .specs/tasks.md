# Plano de Tarefas — `ai-compact` (v0.1 MVP)

> Acompanhe a implementação na ordem das fases abaixo, **uma tarefa por vez** (*dividir para conquistar*). Marque uma task como `[x]` somente quando **todos** os critérios globais e os requisitos específicos da task forem atendidos.

---

## Critérios Globais de Conclusão (Definition of Done — Obrigatório para TODA task)

1. **Simulação prévia aprovada:** antes de escrever código ou editar artefatos, criar e testar a simulação da etapa (entradas, saídas, fluxos, casos de borda e falhas) contra `.specs/requirements.md` e `.specs/design.md`. **Só avançar para código e testes se a simulação passar.**
2. **Propósito geral e aderência estrita às specs:** nenhum vocabulário específico hardcoded no código Python; nenhum desvio silencioso da gramática `@1`, da ordem canônica, do isolamento de `---PAYLOAD---` ou da regra de zero dependências obrigatórias.
3. **Testes de regressão automatizados:** a suíte completa (`python -m unittest discover -s tests -v`) deve executar sem erros ou regressões ao final da task (a partir da primeira task com testes).

---

## Fase 1 — Dicionários Plugáveis e Template de Bootstrap

- [x] **T1.1 — Criar `dictionaries/base.json` (vocabulário universal de propósito geral)**
  - **Escopo:** vocabulário global com `version`, `actions` (`A`), `focuses` (`F`), `restrictions` (`R`) e `outputs` (`O`) aplicáveis a qualquer área.
  - **Requisitos para completar:**
    - Simulação prévia validando todas as chaves e descrições contra `.specs/requirements.md` e `.specs/design.md` aprovada.
    - JSON válido em UTF-8 contendo os 12 códigos de `A`, 9 de `F`, 6 de `R` e 8 de `O`, sem chaves duplicadas ou valores vazios.
    - Carregamento validado localmente com `json.loads` sem erros.

- [x] **T1.2 — Criar `dictionaries/governanca.json` (exemplo de domínio plugável)**
  - **Escopo:** vocabulário de exemplo para o domínio `g` (`Governança`) com `targets` (`T`) e extensões opcionais de domínio (`actions`, `focuses`, `restrictions`, `outputs`).
  - **Requisitos para completar:**
    - Simulação prévia validando o esquema extensível (`code`, `name`, `targets`, `actions`, `focuses`, `restrictions`, `outputs`) e ausência de conflitos indesejados aprovada.
    - JSON válido em UTF-8 com todos os 12 alvos e extensões definidos em `.specs/design.md`.
    - Carregamento validado localmente com `json.loads` sem erros.

- [x] **T1.3 — Criar `prompts/bootstrap.txt` (template de propósito geral)**
  - **Escopo:** template de inicialização de sessão para LLMs explicando a gramática geral `@1` (códigos + literais `"..."`), protocolo de resposta (`S`, `C`, `M`, `W`), preservação integral de `---PAYLOAD---` e marcadores `{{BASE_DICTIONARY}}` e `{{DOMAIN_SECTION}}`.
  - **Requisitos para completar:**
    - Simulação prévia da renderização sem domínio (uso geral) e com `--domain g` aprovada.
    - Arquivo criado em UTF-8, claro e agnóstico de área, com placeholders consistentes com `.specs/design.md`.

---

## Fase 2 — Núcleo do Protocolo (`protocol.py`)

- [x] **T2.1 — Implementar exceções e modelos de dados em `protocol.py`**
  - **Escopo:** `CompactError`, `ProtocolSyntaxError`, `CanonicalOrderError`, `UnknownCodeError`, `DictionaryError` e dataclasses congeladas (`ValueToken`, `RequestMessage`, `ResponseMessage`, `DomainDictionary`, `DictionaryRegistry`).
  - **Requisitos para completar:**
    - Simulação prévia das assinaturas, distinção `code` vs `quoted_literal` (`is_literal`), tipos Python 3.10+ e imutabilidade (`frozen=True`) aprovada.
    - Apenas biblioteca padrão do Python utilizada; nenhum vocabulário hardcoded; nenhuma impressão em terminal ou leitura de `sys.argv`.
    - Importável e validável sem erros.

- [x] **T2.2 — Implementar `load_dictionaries()` e resolução hierárquica em `protocol.py`**
  - **Escopo:** carregamento de `dictionaries/base.json`, descoberta automática de `dictionaries/*.json` e resolução `domínio -> base` para `A`, `F`, `R`, `O` e `targets` para `T`.
  - **Requisitos para completar:**
    - Simulação prévia cobrindo carregamento normal, extensão de `A/F/R/O` por domínio, arquivo ausente, JSON inválido, campos obrigatórios faltando e código de domínio duplicado aprovada.
    - `load_dictionaries()` lê UTF-8 e levanta `DictionaryError` em qualquer inconsistência (fail-fast).
    - Qualquer novo `dictionaries/<area>.json` funciona automaticamente sem alterar código Python.

- [x] **T2.3 — Implementar `split_payload()` e `split_unquoted()` em `protocol.py`**
  - **Escopo:** separação de `---PAYLOAD---` e tokenização de campos/listas consciente de aspas duplas (`"..."`) com escapes `\"` e `\\`.
  - **Requisitos para completar:**
    - Simulação prévia cobrindo payload com `\n`/`\r\n`/vazio/pipes/texto `---PAYLOAD---` repetido, cabeçalho multilinha inválido, literais contendo `|` e `,`, escapes `\"` e `\\`, e aspas não fechadas aprovada.
    - Conteúdo após a primeira linha `---PAYLOAD---` preservado **byte a byte**.
    - Aspas não fechadas ou cabeçalho malformado levantam `ProtocolSyntaxError`.

- [x] **T2.4 — Implementar `parse_message()`, `validate_message()`, `serialize_request()` e `serialize_response()` em `protocol.py`**
  - **Escopo:** parsing, validação estrita e serialização canônica de requisições e respostas `@1` (suportando códigos de dicionário, literais `"..."` e alvos livres sem domínio).
  - **Requisitos para completar:**
    - Simulação prévia cobrindo mensagens gerais (sem domínio), mensagens com literais `"..."`, mensagens com domínio plugável, ordem canônica violada, versão != `@1`, `A`/`S` ausentes, mistura de chaves requisição/resposta, listas com vazios/duplicatas e códigos não-citados desconhecidos aprovada.
    - Rejeição fail-fast com a exceção específica correta (`ProtocolSyntaxError`, `CanonicalOrderError`, `UnknownCodeError`).
    - Serialização sempre produz ordem canônica estrita, omite campos vazios, preserva aspas/escapes de literais e mantém `---PAYLOAD---` intacto.

- [x] **T2.5 — Criar suíte de testes de regressão `tests/test_protocol.py`**
  - **Escopo:** testes automatizados cobrindo todo o contrato de `protocol.py`.
  - **Requisitos para completar:**
    - Simulação prévia dos cenários de teste (propósito geral, domínios plugáveis, literais `"..."`, casos de erro e borda) aprovada.
    - Cobertura obrigatória para: *round-trip* `parse -> serialize`, literais com `|` e `,` e `\"`, extensão de vocabulário por domínio, ordem canônica inválida, versão inválida, aspas não fechadas, chaves duplicadas/desconhecidas, fail-fast em códigos inexistentes, respostas `ok`/`err`/`ask` e isolamento byte a byte de `---PAYLOAD---`.
    - `python -m unittest discover -s tests -v` executa com 100% de aprovação.

---

## Fase 3 — Codificador e Decodificador (`encoder.py` e `decoder.py`)

- [x] **T3.1 — Implementar `encoder.py`**
  - **Escopo:** `encode_request()`, `encode_standalone()` (`P1;DICT[...];REQ[...]`) e `read_payload_file()`.
  - **Requisitos para completar:**
    - Simulação prévia cobrindo uso geral sem domínio, uso com literais `"..."`, uso com domínio plugável, `--standalone` (com códigos, misto e 100% literal) e anexo de `--payload-file` aprovada.
    - Modo `--standalone` embute em `DICT[...]` **somente** códigos de dicionário utilizados (nunca literais nem códigos não usados) e gera `P1;REQ[...]` quando não há códigos de dicionário.
    - `read_payload_file()` lê em UTF-8 com `newline=""` preservando qualquer conteúdo integralmente e falha com erro claro se o arquivo não existir.

- [x] **T3.2 — Criar suíte de testes de regressão `tests/test_encoder.py`**
  - **Escopo:** testes automatizados para `encoder.py`.
  - **Requisitos para completar:**
    - Simulação prévia dos casos de teste aprovada.
    - Cobertura para: codificação geral, literais `"..."`, domínio plugável, `--standalone` sem códigos excedentes e caso 100% literal, anexo de payload via arquivo temporário e erros esperados.
    - Suíte completa (`python -m unittest discover -s tests -v`) passando 100% sem regressões em `test_protocol.py`.

- [x] **T3.3 — Implementar `decoder.py`**
  - **Escopo:** `decode_request()`, `decode_response()` e `decode_message()`.
  - **Requisitos para completar:**
    - Simulação prévia verificando expansão de instruções de propósito geral (sem domínio), instruções com literais `"..."`, instruções com domínio plugável (`D:g`), respostas `ok`/`err`/`ask` e mensagens com `---PAYLOAD---` aprovada.
    - Expansão 100% determinística, sem rótulos vazios, removendo aspas delimitadoras de literais e preservando payload intacto.
    - Mensagens inválidas falham antes da expansão.

- [x] **T3.4 — Criar suíte de testes de regressão `tests/test_decoder.py`**
  - **Escopo:** testes automatizados para `decoder.py` e ida e volta com `encoder.py`.
  - **Requisitos para completar:**
    - Simulação prévia dos casos de teste aprovada.
    - Cobertura para: exemplos de propósito geral, exemplo com domínio `g`, literais com pontuação, respostas da IA, preservação integral de payload, rejeição de mensagens inválidas e *round-trip* `encode -> decode`.
    - Suíte completa (`python -m unittest discover -s tests -v`) passando 100% sem regressões.

---

## Fase 4 — Avaliador de Tokens (`tokenizer.py`)

- [x] **T4.1 — Implementar contagem de tokens em `tokenizer.py`**
  - **Escopo:** `count_tokens()` com suporte opcional a `tiktoken` e estimador offline calibrado e determinístico.
  - **Requisitos para completar:**
    - Simulação prévia do comportamento com `tiktoken` presente e ausente (fallback offline) em textos gerais e comandos `@1` aprovada.
    - Funciona 100% offline sem `tiktoken` instalado; quando `tiktoken` estiver disponível, utiliza-o automaticamente e informa o backend no resultado.
    - Saída determinística para a mesma entrada.

- [x] **T4.2 — Implementar `evaluate_compact_message()` e regra de recomendação em `tokenizer.py`**
  - **Escopo:** cálculo de `TokenReport`, economia absoluta/percentual, regra `>= 15%` e `>= 5` tokens e formatação de relatório/alerta.
  - **Requisitos para completar:**
    - Simulação prévia cobrindo fronteiras exatas (`15.0%` e `5` tokens, `14.9%` e `5` tokens, `20%` e `4` tokens), divisão por zero segura, mensagens com literais e mensagens com `---PAYLOAD---` aprovada.
    - Comparação feita sobre o cabeçalho compactado vs cabeçalho expandido pelo `decoder.py` (sem distorção por payload inalterado).
    - Emite recomendação positiva apenas quando ambas as condições são satisfeitas; caso contrário gera alerta orientando uso de português direto.

- [x] **T4.3 — Criar suíte de testes de regressão `tests/test_tokenizer.py`**
  - **Escopo:** testes automatizados para `tokenizer.py`.
  - **Requisitos para completar:**
    - Simulação prévia dos cenários (incluindo mock de `tiktoken` e fallback offline) aprovada.
    - Cobertura para: estimador offline, integração com `tiktoken` via mock, casos de fronteira (`15%` / `5` tokens), mensagens curtas/literais com alerta e mensagens com `---PAYLOAD---`.
    - Suíte completa (`python -m unittest discover -s tests -v`) passando 100% sem regressões.

---

## Fase 5 — Interface CLI (`main.py`)

- [ ] **T5.1 — Implementar `main.py` com todos os subcomandos**
  - **Escopo:** `encode`, `decode`, `validate`, `tokens`, `bootstrap` e `test` via `argparse`.
  - **Requisitos para completar:**
    - Simulação prévia de todos os comandos, flags (`-d`, `-a`, `-t`, `-f`, `-r`, `-i`, `-o`, `-x`, `--payload-file`, `--standalone`, `--domain`) e leitura via argumento ou `stdin` aprovada.
    - `main.py` apenas orquestra argumentos, chama módulos de domínio e formata saída (sem duplicar regras de protocolo).
    - `python main.py test` executa toda a suíte `unittest` em `tests/`.

- [ ] **T5.2 — Validar exit codes, `stdout`/`stderr` e testes de regressão da CLI**
  - **Escopo:** padronização de códigos de saída (`0` sucesso, `1` erro de validação/domínio/arquivo/teste, `2` erro de argumento CLI) e separação limpa entre `stdout` e `stderr`.
  - **Requisitos para completar:**
    - Simulação prévia de cenários de sucesso e falha em cada subcomando aprovada.
    - Erros sempre vão para `stderr` com mensagens claras em português; saídas válidas vão puras para `stdout`.
    - Testes de regressão automatizados cobrindo os subcomandos da CLI adicionados e suíte completa passando 100%.

---

## Fase 6 — Validação End-to-End da v0.1

- [ ] **T6.1 — Executar regressão completa sem dependências externas**
  - **Escopo:** validar `python main.py test` e `python -m unittest discover -s tests -v`.
  - **Requisitos para completar:**
    - Verificação do ambiente confirmando execução com Python 3.10+ sem exigir pacotes externos.
    - 100% dos testes passando com exit code `0` em ambos os comandos.

- [ ] **T6.2 — Executar todos os comandos de exemplo do `README.md`**
  - **Escopo:** smoke test end-to-end com exemplos de propósito geral (sem domínio e com literais) e com domínio plugável (`--domain g`), cobrindo `encode`, `--payload-file`, `--standalone`, `decode`, `validate`, `tokens` e `bootstrap`.
  - **Requisitos para completar:**
    - Simulação prévia da saída esperada de cada comando do `README.md` comparada com a execução real.
    - Todas as saídas conferem com o `README.md`, `.specs/requirements.md` e `.specs/design.md`.

- [ ] **T6.3 — Atualizar o Roadmap no `README.md`**
  - **Escopo:** marcar o item `v0.1 (MVP)` como concluído no `README.md`.
  - **Requisitos para completar:**
    - Todas as tasks anteriores (`T1.1` até `T6.2`) marcadas como `[x]`.
    - Suíte de regressão completa executada uma última vez com 100% de aprovação após o encerramento.
