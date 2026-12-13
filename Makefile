# callmemaybe - task automation. See README.md for what each rule is for.

MODULE    := src
FUNCTIONS := data/input/functions_definition.json
INPUT     := data/input/function_calling_tests.json
OUTPUT    := data/output/function_calls.json
TRACE     := bonus/traces/trace.json
MODEL     := qwen

# the tester lives in bonus/test/src/; another one: make test TESTER=path
TESTER    ?= bonus/test/src/run_tests.py
# make test CASES="errors subject": empty = the tester's default
CASES     ?=

# 42 machines: venv, uv cache and model in /goinfre (home quota is 4.7 GB)
ifneq ($(wildcard /goinfre),)
    export UV_PROJECT_ENVIRONMENT ?= /goinfre/$(USER)/callmemaybe-venv
    export UV_CACHE_DIR ?= /goinfre/$(USER)/uv-cache
    export HF_HOME ?= /goinfre/$(USER)/hf
endif
VENV := $(or $(UV_PROJECT_ENVIRONMENT),.venv)

# make show: textual goes in the same venv
# (define: a variable of several lines, each one runs as a command)
define SHOW_SETUP
mkdir -p $(dir $(VENV))
uv sync --group show
endef

# MODEL=all: every model, one output + log (+ errors) per model
ALL_MODELS := qwen smol granite lfm olmo llama
MODELS     := $(if $(filter all,$(MODEL)),$(ALL_MODELS),$(MODEL))
# make test UNCONSTRAINED=true: each set also decoded unconstrained, to compare
TEST_MODE   = $(if $(filter true,$(UNCONSTRAINED)),--mode both)
# PATIENCE=N: the tester waits N times longer (a slow laptop: 6)
TEST_WAIT   = $(if $(PATIENCE),--patience $(PATIENCE))
# FORCE=true: run every set again, even the ones with a saved result
TEST_FORCE  = $(if $(filter true,$(FORCE)),--force)
# make test keeps each finished set in saved/<machine>/: the shows replay
# this machine's, else another machine's (TESTS="folder ..." for others)
SAVED       = bonus/test/saved
MACHINE    ?= $(shell uv run python $(TESTER) --machine)
SHOWN       = $(or $(TESTS),$(wildcard $(SAVED)/$(MACHINE)),$(firstword $(wildcard $(SAVED)/*)))
STAMP      := $(shell date +%Y%m%d-%H%M%S)
COMPARE    := bonus/traces/compare_$(STAMP)

ARGS := --functions_definition $(FUNCTIONS) \
        --input $(INPUT) \
        --output $(OUTPUT) \
        --model $(MODEL)

MYPY_FLAGS := --warn-return-any \
              --warn-unused-ignores \
              --ignore-missing-imports \
              --disallow-untyped-defs \
              --check-untyped-defs

# Colours for the help screen. ESC is built with printf so the escape
# character is stored literally and any printf prints it as it is.
ESC          := $(shell printf '\033')
BOLD         := $(ESC)[1m
DIM          := $(ESC)[2m
# title: gold-green letters in front, blue-violet shadow behind
GOLD         := $(ESC)[1;38;5;178m
VIOLET       := $(ESC)[0;38;5;56m
# one colour per box: its border and its command name
SOFT_GREEN   := $(ESC)[32m
SOFT_CYAN    := $(ESC)[36m
SOFT_YELLOW  := $(ESC)[33m
SOFT_MAGENTA := $(ESC)[35m
SOFT_RED     := $(ESC)[31m
SOFT_WHITE   := $(ESC)[37m
RESET        := $(ESC)[0m

.PHONY: help install show show-compare show-tests show-unhinged run debug clean \
	lint lint-strict test

# First target of the file, so a bare "make" lands here.
help:
	@# letters (█) gold, the shadow around them violet
	@printf '$(BOLD)'
	@printf '%s\n' \
	'  ╔════════════════════════════════════════════════════════════════════╗' \
	'  ║                                                                    ║' \
	'  ║       ██████╗ █████╗ ██╗     ██╗         ███╗   ███╗███████╗       ║' \
	'  ║      ██╔════╝██╔══██╗██║     ██║         ████╗ ████║██╔════╝       ║' \
	'  ║      ██║     ███████║██║     ██║         ██╔████╔██║█████╗         ║' \
	'  ║      ██║     ██╔══██║██║     ██║         ██║╚██╔╝██║██╔══╝         ║' \
	'  ║      ╚██████╗██║  ██║███████╗███████╗    ██║ ╚═╝ ██║███████╗       ║' \
	'  ║       ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝    ╚═╝     ╚═╝╚══════╝       ║' \
	'  ║                                                                    ║' \
	'  ║           ███╗   ███╗ █████╗ ██╗   ██╗██████╗ ███████╗             ║' \
	'  ║           ████╗ ████║██╔══██╗╚██╗ ██╔╝██╔══██╗██╔════╝             ║' \
	'  ║           ██╔████╔██║███████║ ╚████╔╝ ██████╔╝█████╗               ║' \
	'  ║           ██║╚██╔╝██║██╔══██║  ╚██╔╝  ██╔══██╗██╔══╝               ║' \
	'  ║           ██║ ╚═╝ ██║██║  ██║   ██║   ██████╔╝███████╗             ║' \
	'  ║           ╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═════╝ ╚══════╝             ║' \
	'  ║                                                                    ║' \
	'  ║         natural language prompts → function calls in JSON          ║' \
	'  ║          by constrained decoding on small byte-level LLMs          ║' \
	'  ║            Qwen3-0.6B · SmolLM2-360M · Granite-4.0-350M            ║' \
	'  ║                LFM2-350M · OLMo-2-1B · Llama-3.2-1B                ║' \
	'  ║                                                                    ║' \
	'  ║                        anade-mo @42Rome                            ║' \
	'  ║                                                                    ║' \
	'  ╚════════════════════════════════════════════════════════════════════╝' | sed 's/█/$(GOLD)█$(VIOLET)/g; s/^/$(VIOLET)/'
	@printf '$(RESET)'
	@# one box per command, its border in the colour of the command
	@#  every box: names in 24 columns (the longest, test UNCONSTRAINED=true
	@#  and show-unhinged), descriptions in 34
	@printf '  $(SOFT_GREEN)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_GREEN)║$(RESET)  make $(SOFT_GREEN)%-24s$(RESET) %-34s  $(SOFT_GREEN)║$(RESET)\n' \
	'install' 'set up the venv (goinfre at 42)'
	@printf '  $(SOFT_GREEN)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '  $(SOFT_CYAN)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'run' 'decode the prompts, write'
	@printf '  $(SOFT_CYAN)║$(RESET)       %-24s %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'' '$(OUTPUT)'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'run MODEL=X' 'X: all qwen smol granite'
	@printf '  $(SOFT_CYAN)║$(RESET)       %-24s %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'' 'lfm olmo llama'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'show' 'replay the last make run'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'show-compare' 'the last run MODEL=all'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'show-tests' 'the saved make test as slides'
	@printf '  $(SOFT_CYAN)║$(RESET)  make $(SOFT_CYAN)%-24s$(RESET) %-34s  $(SOFT_CYAN)║$(RESET)\n' \
	'show-unhinged' 'the same, with vs without masks'
	@printf '  $(SOFT_CYAN)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '  $(SOFT_YELLOW)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_YELLOW)║$(RESET)  make $(SOFT_YELLOW)%-24s$(RESET) %-34s  $(SOFT_YELLOW)║$(RESET)\n' \
	'debug' 'the same run, under pdb'
	@printf '  $(SOFT_YELLOW)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '  $(SOFT_MAGENTA)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_MAGENTA)║$(RESET)  make $(SOFT_MAGENTA)%-24s$(RESET) %-34s  $(SOFT_MAGENTA)║$(RESET)\n' \
	'lint' 'flake8 + mypy, subject flags'
	@printf '  $(SOFT_MAGENTA)║$(RESET)  make $(SOFT_MAGENTA)%-24s$(RESET) %-34s  $(SOFT_MAGENTA)║$(RESET)\n' \
	'lint-strict' 'flake8 + mypy --strict'
	@printf '  $(SOFT_MAGENTA)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '  $(SOFT_RED)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test' 'errors + subject sets, on qwen'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test CASES=X' 'X: all errors subject'
	@printf '  $(SOFT_RED)║$(RESET)       %-24s %-34s  $(SOFT_RED)║$(RESET)\n' \
	'' 'moulinette peers hard'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test MODEL=X' 'X: all qwen smol granite'
	@printf '  $(SOFT_RED)║$(RESET)       %-24s %-34s  $(SOFT_RED)║$(RESET)\n' \
	'' 'lfm olmo llama'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test PATIENCE=N' 'N times longer time limits'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test FORCE=true' 'run again the sets already saved'
	@printf '  $(SOFT_RED)║$(RESET)  make $(SOFT_RED)%-24s$(RESET) %-34s  $(SOFT_RED)║$(RESET)\n' \
	'test UNCONSTRAINED=true' 'compare with/without constraints'
	@printf '  $(SOFT_RED)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '  $(SOFT_WHITE)╔════════════════════════════════════════════════════════════════════╗$(RESET)\n'
	@printf '  $(SOFT_WHITE)║$(RESET)  make $(SOFT_WHITE)%-24s$(RESET) %-34s  $(SOFT_WHITE)║$(RESET)\n' \
	'clean' 'remove __pycache__ and tool caches'
	@printf '  $(SOFT_WHITE)╚════════════════════════════════════════════════════════════════════╝$(RESET)\n'
	@printf '\n'


install:
	mkdir -p $(dir $(VENV))
	uv sync

# make show: replay the newest run, make run's trace or a compare folder
show:
	$(SHOW_SETUP)
	uv run python -m bonus.show.src \
		$$(ls -td $(TRACE) bonus/traces/compare_*/ 2>/dev/null | head -1 | grep . || echo $(TRACE))

# make show-compare: the newest make run MODEL=all, all models side by side
show-compare:
	$(SHOW_SETUP)
	uv run python -m bonus.show.src \
		$$(ls -td bonus/traces/compare_*/ 2>/dev/null | head -1 | grep . \
		|| { echo "no compare folder: make run MODEL=all" >&2; exit 1; })

# make show-tests [TESTS="folder ..."]: this machine's saved results;
# several folders are shown as one (a finished model replaces a stopped one)
show-tests:
	$(SHOW_SETUP)
	uv run python -m bonus.show.src.tests $(SHOWN)

# the unhinged show: the runs with the masks next to the runs without
show-unhinged:
	$(SHOW_SETUP)
	uv run python -m bonus.show.src.tests --masks $(SHOWN)

#  MODEL=all: each model's output, log, trace and report (if any) in one folder
run:
ifeq ($(MODEL),all)
	mkdir -p $(COMPARE)
	@for model in $(ALL_MODELS); do \
		uv run python -m $(MODULE) --functions_definition $(FUNCTIONS) \
			--input $(INPUT) --model $$model \
			--output $(COMPARE)/$${model}_$(STAMP).json \
			2>&1 | tee $(COMPARE)/$${model}_$(STAMP).log; \
		mv $(TRACE) $(COMPARE)/$${model}_trace.json; \
		if [ -f data/reports/errors.json ]; then \
			mv data/reports/errors.json \
				$(COMPARE)/$${model}_$(STAMP)_errors.json; \
		fi; \
	done
	@echo; grep -h "prompts solved" $(COMPARE)/*.log
else
	uv run python -m $(MODULE) $(ARGS)
endif

debug:
	uv run python -m pdb -m $(MODULE) $(ARGS)

clean:
	find . -type d -name '__pycache__' -not -path './.venv/*' -exec rm -rf {} +
	rm -rf .mypy_cache

lint:
	uv run flake8 .
	uv run mypy . $(MYPY_FLAGS)

lint-strict:
	uv run flake8 .
	uv run mypy . --strict

test:
	uv run python $(TESTER) $(CASES) --model $(MODELS) $(TEST_MODE) $(TEST_WAIT) \
		$(TEST_FORCE)
