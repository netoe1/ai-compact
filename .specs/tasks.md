# Plano de Tarefas — `ai-compact` (v0.1 MVP)

> Acompanhe a implementação na ordem das fases abaixo. Marque cada item como `[x]` somente após a implementação e os testes correspondentes passarem.

---

## Fase 1 — Dicionários e Template de Bootstrap

- [ ] **T1.1** Criar `dictionaries/base.json` com todos os códigos de `actions` (`A`), `focuses` (`F`), `restrictions` (`R`) e `outputs` (`O`) definidos em `.specs/requirements.md` e `.specs/design.md`.
- [ ] **T1.2** Criar `dictionaries/governanca.json` para o domínio `g` (`Governança`) com os 12 alvos (`gt`, `v3`, `kb`, `hm`, `sb`, `pj`, `et`, `at`, `sv`, `mp`, `tp`, `api`).
- [ ] **T1.3** Criar `prompts/bootstrap.txt` contendo as regras do protocolo `@1`, protocolo de resposta da IA (`S`, `C`, `M`, `W`), preservação de `---PAYLOAD---` e marcadores de injeção de dicionários.

---

## Fase 2 — Núcleo do Protocolo (`protocol.py`)

- [ ] **T2.1** Implementar exceções (`CompactError`, `ProtocolSyntaxError`, `CanonicalOrderError`, `UnknownCodeError`, `DictionaryError`) e dataclasses (`RequestMessage`, `ResponseMessage`, `DomainDictionary`, `DictionaryRegistry`).
- [ ] **T2.2** Implementar `load_dictionaries()` com carregamento de `base.json` e descoberta automática de domínios em `dictionaries/*.json` (com validação fail-fast).
- [ ] **T2.3** Implementar `split_payload()` garantindo isolamento integral do conteúdo após `---PAYLOAD---` (suportando `\n` e `\r\n`, inclusive `---PAYLOAD---` repetido dentro do código).
- [ ] **T2.4** Implementar `parse_message()`, `validate_message()`, `serialize_request()` e `serialize_response()` com verificação rigorosa de versão (`@1`), ordem canônica, campos obrigatórios, listas sem duplicatas/vazios e validação contra os dicionários.
- [ ] **T2.5** Criar `tests/test_protocol.py` cobrindo casos válidos (requisição e resposta), ordem canônica quebrada, versão inválida, chaves duplicadas/desconhecidas, códigos inexistentes e isolamento de payload.

---

## Fase 3 — Codificador e Decodificador (`encoder.py` e `decoder.py`)

- [ ] **T3.1** Implementar `encoder.py` com `encode_request()`, `encode_standalone()` (`P1;DICT[...];REQ[...]`) e `read_payload_file()` (UTF-8 sem alterar quebras de linha).
- [ ] **T3.2** Criar `tests/test_encoder.py` testando codificação padrão, modo `--standalone` (apenas códigos usados), anexo de arquivo como payload, normalização/validação de listas e erros esperados.
- [ ] **T3.3** Implementar `decoder.py` com `decode_request()`, `decode_response()` e `decode_message()` produzindo português determinístico idêntico ao exemplo canônico do `README.md` e preservando `---PAYLOAD---`.
- [ ] **T3.4** Criar `tests/test_decoder.py` testando o exemplo exato do `README.md`, requisições parciais, respostas da IA (`ok`, `err`, `ask`), preservação de payload e ida e volta (*round-trip*) com `encoder.py`.

---

## Fase 4 — Avaliador de Tokens (`tokenizer.py`)

- [ ] **T4.1** Implementar `tokenizer.py` com `count_tokens()` (suporte opcional a `tiktoken` + fallback offline calibrado e determinístico) e `evaluate_compact_message()` retornando `TokenReport`.
- [ ] **T4.2** Aplicar regra de recomendação (`saved_percent >= 15.0` e `saved_tokens >= 5`) e formatação clara do relatório/alerta.
- [ ] **T4.3** Criar `tests/test_tokenizer.py` testando o estimador offline, simulação de `tiktoken` (via mock), casos de fronteira (`15%` / `5` tokens), mensagens curtas com alerta e mensagens com `---PAYLOAD---`.

---

## Fase 5 — Interface CLI (`main.py`)

- [ ] **T5.1** Implementar `main.py` com `argparse` e subcomandos:
  - `encode` (`-d`, `-a`, `-t`, `-f`, `-r`, `-i`, `-o`, `-x`, `--payload-file`, `--standalone`)
  - `decode` (argumento ou stdin)
  - `validate` (argumento ou stdin)
  - `tokens` (argumento ou stdin)
  - `bootstrap` (`--domain`)
  - `test` (execução de `unittest` em `tests/`)
- [ ] **T5.2** Garantir exit codes padronizados (`0` sucesso, `1` erro de domínio/validação/teste, `2` erro de argumento CLI) e separação limpa entre `stdout` e `stderr`.

---

## Fase 6 — Validação End-to-End da v0.1

- [ ] **T6.1** Executar `python main.py test` e `python -m unittest discover -s tests -v` verificando 100% de aprovação sem dependências externas.
- [ ] **T6.2** Executar manualmente todos os comandos de exemplo do `README.md` (`encode`, `--payload-file`, `--standalone`, `decode`, `validate`, `tokens`, `bootstrap --domain g`) e confirmar aderência total às especificações.
- [ ] **T6.3** Revisar o checklist do Roadmap no `README.md` (marcar v0.1 quando concluída).
