PYTHON ?= python3
DOMAIN ?=
MSG ?=
ARGS ?= -a r -t '"Relatório trimestral"' -f cl,cn -r nf -o list

.DEFAULT_GOAL := help

.PHONY: help test test-unittest encode decode validate tokens bootstrap demo clean

help:
	@echo "ai-compact — comandos disponíveis:"
	@echo ""
	@echo "  make test                     Executa a suíte de regressão (main.py test)"
	@echo "  make test-unittest            Executa unittest discover -s tests -v"
	@echo "  make demo                     Executa demonstração end-to-end da CLI"
	@echo "  make encode [ARGS='...']      Codifica uma instrução @1"
	@echo "  make decode MSG='@1|...'      Decodifica uma mensagem @1"
	@echo "  make validate MSG='@1|...'    Valida uma mensagem @1"
	@echo "  make tokens MSG='@1|...'      Analisa economia de tokens de uma mensagem @1"
	@echo "  make bootstrap [DOMAIN=g]     Exibe o prompt de bootstrap (geral ou com domínio)"
	@echo "  make clean                    Remove arquivos __pycache__ e *.pyc"

test:
	$(PYTHON) main.py test

test-unittest:
	$(PYTHON) -m unittest discover -s tests -v

encode:
	$(PYTHON) main.py encode $(ARGS)

decode:
	@if [ -z '$(MSG)' ]; then echo "Uso: make decode MSG='@1|A:r|T:\"Relatório\"'" >&2; exit 2; fi
	$(PYTHON) main.py decode '$(MSG)'

validate:
	@if [ -z '$(MSG)' ]; then echo "Uso: make validate MSG='@1|A:r|T:\"Relatório\"'" >&2; exit 2; fi
	$(PYTHON) main.py validate '$(MSG)'

tokens:
	@if [ -z '$(MSG)' ]; then echo "Uso: make tokens MSG='@1|A:r|T:\"Relatório\"'" >&2; exit 2; fi
	$(PYTHON) main.py tokens '$(MSG)'

bootstrap:
	@if [ -n '$(DOMAIN)' ]; then \
		$(PYTHON) main.py bootstrap --domain '$(DOMAIN)'; \
	else \
		$(PYTHON) main.py bootstrap; \
	fi

demo:
	@echo "=== 1. Encode (propósito geral) ==="
	$(PYTHON) main.py encode -a r -t '"Relatório trimestral"' -f cl,cn -r nf -o list
	@echo ""
	@echo "=== 2. Encode (standalone) ==="
	$(PYTHON) main.py encode -a r -t '"Relatório Q4"' -f cl -r nf -o list --standalone
	@echo ""
	@echo "=== 3. Decode ==="
	$(PYTHON) main.py decode '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'
	@echo ""
	@echo "=== 4. Validate ==="
	$(PYTHON) main.py validate '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'
	@echo ""
	@echo "=== 5. Tokens ==="
	$(PYTHON) main.py tokens '@1|A:r|T:"Relatório trimestral"|F:cl,cn|R:nf|O:list'

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.py[co]" -delete
