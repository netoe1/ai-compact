# AGENTS.md — Instruções para Agentes de IA (`ai-compact`)

Este arquivo define as diretrizes obrigatórias para qualquer agente de IA que trabalhe no repositório `ai-compact`.

---

## 1. Visão Geral do Projeto

O **`ai-compact`** é uma ferramenta CLI local e offline em **Python 3.10+** para codificação e decodificação determinística de instruções estruturadas no protocolo **`@1`**, voltada à redução mensurável do consumo de tokens em sessões recorrentes com LLMs — sem alterar código-fonte nem comprometer clareza técnica.

### Fonte de Verdade (Spec-Driven Development)

Antes de propor ou implementar qualquer alteração, consulte sempre nesta ordem:

1. [README.md](README.md) — visão geral, exemplos públicos de CLI e roadmap.
2. [.specs/requirements.md](.specs/requirements.md) — requisitos funcionais, não-funcionais e critérios de aceitação.
3. [.specs/design.md](.specs/design.md) — arquitetura, contratos de módulos, gramática do protocolo e esquemas JSON.
4. [.specs/tasks.md](.specs/tasks.md) — plano incremental de implementação da v0.1 (MVP).

Se houver conflito entre código e especificação, corrija ou alinhe ambos explicitamente — nunca introduza desvios silenciosos no protocolo `@1`.

---

## 2. Regras Invioláveis

1. **Zero dependências externas obrigatórias (v0.1):** use exclusivamente a biblioteca padrão do Python (`argparse`, `dataclasses`, `json`, `pathlib`, `re`, `sys`, `unittest`, etc.). `tiktoken` deve ser tratado apenas como dependência **opcional** com fallback offline determinístico.
2. **100% local e offline:** nunca faça chamadas de rede ou telemetria.
3. **Determinismo absoluto:** a mesma entrada deve sempre produzir exatamente a mesma saída (ordem de campos, formatação, expansão em português e estimativa de tokens).
4. **Ordem canônica estrita:**
   - Requisição: `@1|D:<dominio>|A:<acao>|T:<alvo>|F:<foco>|R:<restricoes>|I:<entrada>|O:<saida>|X:<extra>` (`@1` e `A` obrigatórios; campos vazios omitidos).
   - Resposta: `@1|S:<status>|C:<arquivos>|M:<mudancas>|W:<alertas>` (`@1` e `S` obrigatórios).
   - Nunca reordene silenciosamente uma mensagem inválida durante `validate` ou `decode` — falhe rápido (*fail-fast*).
5. **Isolamento integral do payload:** tudo que vier após a linha delimitadora `---PAYLOAD---` deve ser preservado **byte a byte** (sem alterar indentação, espaços finais, quebras de linha internas ou conteúdo de código).
6. **Fail-fast em códigos desconhecidos:** ações, focos, restrições, saídas, domínios ou alvos não reconhecidos nos dicionários carregados devem gerar erro claro e explícito (sem adivinhação ou fallback silencioso).
7. **Critério objetivo de economia de tokens:** a compactação só deve ser recomendada quando a economia for **>= 15%** **e** **>= 5 tokens** em relação à instrução expandida.
8. **Execução sempre por etapas (dividir para conquistar):** quebre qualquer tarefa em etapas pequenas, incrementais e independentemente verificáveis antes de implementar.
9. **Simulação prévia obrigatória antes do código:** antes de escrever qualquer código, crie e teste uma **simulação** do que será escrito (entradas, saídas, fluxos, casos de borda e falhas). **Só escreva código e rode os testes automatizados se a simulação passar.**
10. **Testes de regressão automatizados:** toda funcionalidade ou correção deve ser protegida por testes de regressão automatizados executados integralmente a cada etapa.

---

## 3. Estrutura Alvo do Repositório

```text
ai-compact/
├── AGENTS.md                # Instruções para agentes de IA (este arquivo)
├── README.md                # Documentação principal
├── .specs/
│   ├── requirements.md      # Requisitos funcionais e não-funcionais
│   ├── design.md            # Arquitetura, gramática e contratos técnicos
│   └── tasks.md             # Checklist de tarefas da v0.1
├── main.py                  # Interface CLI (encode, decode, validate, tokens, bootstrap, test)
├── protocol.py              # Gramática, parser, serializador, validador e loader de dicionários
├── encoder.py               # Codificação @1 (modo sessão e --standalone)
├── decoder.py               # Expansão determinística de @1 para português legível
├── tokenizer.py             # Contagem de tokens (tiktoken opcional + estimador offline) e economia
├── dictionaries/
│   ├── base.json            # Vocabulário global (A, F, R, O)
│   └── governanca.json      # Vocabulário de domínio (D:g e seus alvos T)
├── prompts/
│   └── bootstrap.txt        # Template de inicialização de sessão para LLMs
└── tests/
    ├── test_protocol.py
    ├── test_encoder.py
    ├── test_decoder.py
    └── test_tokenizer.py
```

---

## 4. Padrões de Código e Convenções

- **Versão do Python:** compatível com Python 3.10+ (use `list[str]`, `dict[str, str]`, `str | None`).
- **Tipagem e modelos:** prefira `@dataclass(frozen=True)` para mensagens parseadas e relatórios; anote tipos em todas as funções públicas.
- **Erros explícitos:** centralize exceções específicas do domínio em `protocol.py` (ex.: `CompactError`, `ProtocolSyntaxError`, `CanonicalOrderError`, `UnknownCodeError`, `DictionaryError`) e converta-as em mensagens legíveis no `stderr` na camada CLI (`main.py`).
- **Idioma:**
  - Nomes de módulos, classes, funções, variáveis e chaves internas em **inglês**.
  - Mensagens voltadas ao usuário (saída do `decoder.py`, alertas de CLI, documentação e prompts) em **português do Brasil**, alinhadas ao [README.md](README.md).
- **Separação de responsabilidades:**
  - `protocol.py` não imprime nada no terminal nem lê `sys.argv`.
  - `encoder.py`, `decoder.py` e `tokenizer.py` expõem funções puras testáveis sem depender da CLI.
  - `main.py` apenas interpreta argumentos, chama os módulos de domínio, formata a saída e define o exit code.
- **Escopo enxuto:** não implemente funcionalidades da v0.2 (múltiplos domínios `D:g+fe`, histórico de auditoria) ou v0.3 (interface web) durante a v0.1, exceto manter o design limpo e extensível para elas.

---

## 5. Testes de Regressão Automatizados e Verificação

Use **testes de regressão automatizados** (`unittest`) em todas as etapas. Sempre execute a suíte completa após alterar código ou dicionários para garantir que nenhuma mudança quebre comportamentos já validados:

```bash
python main.py test
# ou
python -m unittest discover -s tests -v
```

Todo módulo novo, alterado ou correção de bug deve adicionar testes de regressão correspondentes e manter cobertura para:
- Ida e volta (*round-trip*) `encode -> decode` e `parse -> serialize`.
- Rejeição de ordem canônica incorreta, versão inválida e campos obrigatórios ausentes.
- Fail-fast em códigos desconhecidos (base e domínio).
- Preservação integral de `---PAYLOAD---` (incluindo pipes `|`, linhas em branco e caracteres especiais dentro do código).
- Modo `--standalone` embutindo **somente** os códigos usados na instrução.
- Cálculo de tokens e regra de recomendação (`>= 15%` e `>= 5` tokens), tanto com fallback offline quanto com `tiktoken` (via mock ou instalação local).

---

## 6. Fluxo de Trabalho do Agente (Obrigatório)

1. **Dividir para conquistar (sempre por etapas):** leia `.specs/tasks.md` e selecione uma única etapa pequena e coesa por vez. Nunca tente implementar múltiplas fases de uma só vez.
2. **Criar e testar a simulação antes de escrever código:** antes de criar ou editar código de produção, faça uma **simulação** detalhada do que será escrito (contratos, fluxo de execução, exemplos reais de entrada/saída, casos de borda e cenários de erro) e valide-a contra `.specs/requirements.md` e `.specs/design.md`.
3. **Gate de simulação:** **só escreva código e execute os testes se a simulação passar** sem falhas ou desvios da especificação. Se algum cenário falhar na simulação, corrija o desenho e simule novamente antes de codificar.
4. **Implementar a etapa + testes de regressão automatizados:** escreva o menor conjunto coerente de código para a etapa aprovada na simulação e adicione os testes unitários e de regressão automatizados correspondentes em `tests/`.
5. **Executar a regressão completa:** rode `python -m unittest discover -s tests -v` e os comandos de fumaça aplicáveis do `README.md`.
6. **Concluir a etapa:** marque a tarefa concluída em `.specs/tasks.md` somente após todos os testes de regressão passarem, e então avance para a próxima etapa.
