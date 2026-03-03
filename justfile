# Market Industry Classification System
# Run `just` to see all available recipes

set quiet

default:
    @just --list --unsorted

# ─── Setup ──────────────────────────────────────────────────────────────────────

# Install production dependencies only
[group('setup')]
install:
    uv pip install -e .

# Sync all dev dependencies (fast when already installed)
[group('setup')]
sync:
    uv pip install -e ".[dev]"

# Full dev environment setup (sync + pre-commit hooks)
[group('setup')]
install-dev: sync
    uv run pre-commit install

# ─── Analysis ───────────────────────────────────────────────────────────────────

# Analyze stocks by SIC code (default: 2834 Pharmaceuticals)
[group('analysis')]
analyze sic="2834":
    uv run python src/processors/process_snapshot.py -s {{ sic }}

# Analyze stocks by SIC code with debug output
[group('analysis')]
analyze-verbose sic="2834":
    uv run python src/processors/process_snapshot.py -s {{ sic }} --verbose

# Generate market snapshot for all tracked companies
[group('analysis')]
snapshot:
    uv run python src/processors/snapshot.py

# ─── Data ───────────────────────────────────────────────────────────────────────

# Update company data from SEC EDGAR API
[group('data')]
update-sec:
    uv run python src/processors/SEC_api_update.py

# Run full database update pipeline (scrape + import + verify)
[group('data')]
update-db:
    uv run python scripts/update_database.py --full-update

# Initialize database from scratch
[group('data')]
init-db:
    uv run python src/database/create_sic_table_db.py
    uv run python src/database/import_sic_data.py
    bash scripts/import_sec_sic_codes.sh

# ─── Formatting ─────────────────────────────────────────────────────────────────

# Format code with black + isort
[group('code quality')]
fmt:
    uv run black src/ tests/
    uv run isort src/ tests/

# Check formatting without modifying files
[group('code quality')]
fmt-check:
    uv run black --check src/ tests/
    uv run isort --check-only src/ tests/

# ─── Linting ────────────────────────────────────────────────────────────────────

# Lint with ruff (strict) and flake8 (reporting)
[group('code quality')]
lint:
    uv run ruff check src/ tests/
    -uv run flake8 src/ tests/

# Auto-fix lint issues where possible
[group('code quality')]
lint-fix:
    uv run ruff check --fix src/ tests/
    uv run autoflake --remove-all-unused-imports --remove-unused-variables --in-place --recursive src/ tests/

# ─── Type Checking ──────────────────────────────────────────────────────────────

# Run mypy strict type checking
[group('code quality')]
typecheck:
    -uv run mypy src/

# ─── Testing ────────────────────────────────────────────────────────────────────

# Run all tests with coverage
[group('testing')]
test *args:
    uv run pytest {{ args }}

# Run unit tests only
[group('testing')]
test-unit:
    uv run pytest -m unit

# Run integration tests only
[group('testing')]
test-integration:
    uv run pytest -m integration

# Run tests excluding slow tests
[group('testing')]
test-fast:
    uv run pytest -m "not slow"

# Run a specific test file
[group('testing')]
test-file path:
    uv run pytest {{ path }} -v

# Run tests with HTML coverage report
[group('testing')]
test-cov:
    uv run pytest --cov=src --cov-report=html --cov-report=term-missing
    @echo "Coverage report: htmlcov/index.html"

# ─── Dead Code ──────────────────────────────────────────────────────────────────

# Detect dead/unused code (confidence >= 60%)
[group('code health')]
dead-code:
    -uv run vulture src/ vulture_whitelist.py --min-confidence 60

# ─── Complexity ─────────────────────────────────────────────────────────────────

# Show functions with cyclomatic complexity >= C (high)
[group('code health')]
complexity:
    uv run radon cc src/ -a -nc

# Show maintainability index for all modules (flag B or worse)
[group('code health')]
maintainability:
    uv run radon mi src/ -nb

# Full complexity report: cyclomatic complexity + maintainability + threshold check
[group('code health')]
complexity-report:
    @echo "══════════════════════════════════════════════"
    @echo " Cyclomatic Complexity (all functions, ranked)"
    @echo "══════════════════════════════════════════════"
    uv run radon cc src/ -a -s
    @echo ""
    @echo "══════════════════════════════════════════════"
    @echo " Maintainability Index (all modules)"
    @echo "══════════════════════════════════════════════"
    uv run radon mi src/ -s
    @echo ""
    @echo "══════════════════════════════════════════════"
    @echo " Threshold Gate: B average, A module, A block"
    @echo "══════════════════════════════════════════════"
    -uv run xenon src/ -b B -m A -a A

# ─── Duplicate Code ─────────────────────────────────────────────────────────────

# Detect duplicate/copy-pasted code blocks (>= 6 similar lines)
[group('code health')]
duplicates:
    -uv run pylint src/ --disable=all --enable=duplicate-code --min-similarity-lines=6

# ─── Security ───────────────────────────────────────────────────────────────────

# Run bandit security scanner
[group('security')]
security:
    -uv run bandit -r src/ -c pyproject.toml

# Audit dependencies for known vulnerabilities
[group('security')]
audit-deps:
    -uv run pip-audit

# ─── Architecture / SRP ────────────────────────────────────────────────────────

# Check Single Responsibility Principle: large files, complex functions, low maintainability
[group('code health')]
srp:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "══════════════════════════════════════════════"
    echo " Files over 300 lines (candidates for splitting)"
    echo "══════════════════════════════════════════════"
    find src/ -name "*.py" -exec awk 'END{if(NR>300) printf "%6d  %s\n", NR, FILENAME}' {} \; | sort -rn || true
    echo ""
    echo "══════════════════════════════════════════════"
    echo " Functions with complexity >= C (consider refactoring)"
    echo "══════════════════════════════════════════════"
    uv run radon cc src/ -nc -s
    echo ""
    echo "══════════════════════════════════════════════"
    echo " Modules with maintainability index B or worse"
    echo "══════════════════════════════════════════════"
    uv run radon mi src/ -nb -s

# Analyze module coupling via import density
[group('code health')]
coupling:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "══════════════════════════════════════════════"
    echo " Import counts per module (highest first)"
    echo "══════════════════════════════════════════════"
    find src/ -name "*.py" ! -name "__init__.py" -exec \
        awk '/^import |^from /{n++} END{if(n>0) printf "%4d  %s\n", n, FILENAME}' {} \; \
        | sort -rn | head -20
    echo ""
    echo "══════════════════════════════════════════════"
    echo " Most-imported internal modules"
    echo "══════════════════════════════════════════════"
    grep -rh "^from src\.\|^import src\." src/ --include="*.py" \
        | sed 's/from \(src\.[a-zA-Z_.]*\).*/\1/' \
        | sed 's/import \(src\.[a-zA-Z_.]*\).*/\1/' \
        | sort | uniq -c | sort -rn | head -15

# Lines of code breakdown
[group('code health')]
loc:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "══════════════════════════════════════════════"
    echo " Lines of code by directory"
    echo "══════════════════════════════════════════════"
    for dir in src/core src/processors src/scrapers src/database src/utils tests scripts; do
        if [ -d "$dir" ]; then
            count=$(find "$dir" -name "*.py" -exec cat {} + 2>/dev/null | wc -l)
            printf "%7d  %s\n" "$count" "$dir"
        fi
    done | sort -rn
    echo ""
    total=$(find src/ tests/ -name "*.py" -exec cat {} + 2>/dev/null | wc -l)
    printf "%7d  TOTAL (src/ + tests/)\n" "$total"

# ─── Profiling ──────────────────────────────────────────────────────────────────

# Profile memory usage of a script (e.g., just profile-mem src/processors/process_snapshot.py)
[group('profiling')]
profile-mem script *args:
    uv run python -m memory_profiler {{ script }} {{ args }}

# ─── Documentation ──────────────────────────────────────────────────────────────

# Check docstring coverage
[group('documentation')]
docs-coverage:
    -uv run docstr-coverage src/ --skip-init --skip-magic

# ─── CI Pipelines ──────────────────────────────────────────────────────────────

# Full CI pipeline: format check, lint, typecheck, test, security, dead code (saves report)
[group('ci')]
ci: sync
    #!/usr/bin/env bash
    report="ci-report-$(date +%Y-%m-%d).txt"
    { just fmt-check && just lint && just typecheck && just test && just security && just dead-code && just audit-deps; } > "$report" 2>&1
    echo "CI report saved to $report"

# Quick CI: format check, lint, fast tests
[group('ci')]
ci-quick: sync fmt-check lint test-fast

# ─── Cleanup ────────────────────────────────────────────────────────────────────

# Remove caches, build artifacts, and generated reports
[group('cleanup')]
clean:
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
    rm -rf htmlcov/ .coverage coverage.xml
    rm -rf build/ dist/
    @echo "Cleaned."

# ─── Meta Recipes ───────────────────────────────────────────────────────────────

# Run all code quality checks: format, lint, typecheck
[group('code quality')]
check: sync fmt lint typecheck

# Run all pre-commit hooks on all files
[group('code quality')]
pre-commit: sync
    uv run pre-commit run --all-files

# Full code audit: security, deps, dead code, duplicates, SRP, complexity, docs (saves report)
[group('ci')]
audit: sync
    #!/usr/bin/env bash
    report="audit-report-$(date +%Y-%m-%d).txt"
    { just security; just audit-deps; just dead-code; just duplicates; just srp; just complexity-report; just docs-coverage; } > "$report" 2>&1
    echo "Audit report saved to $report"
