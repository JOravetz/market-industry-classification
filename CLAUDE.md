# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

JJO Industry Classification System analyzes stock market data by industry sectors using SEC SIC (Standard Industrial Classification) codes. It maps company ticker symbols to their SEC industry classifications for sector-based financial analysis. The system collects data from SEC EDGAR, OSHA, and Alpaca Markets APIs, stores it in SQLite, and outputs `.lis` files (line-separated ticker lists) by SIC code.

## Development Commands

This project uses UV for package management. All commands are available as `just` recipes (`just --list` to see all).

```bash
# Setup
just install                              # Production deps
just install-dev                          # All dev deps + tools (vulture, radon, xenon, pylint, pip-audit)

# Analysis
just analyze 2834                         # Analyze stocks by SIC code (default: 2834 Pharma)
just analyze-verbose 2834                 # With debug output
just snapshot                             # Generate market snapshot

# Data
just update-sec                           # SEC EDGAR data sync
just update-db                            # Full DB update pipeline
just init-db                              # Initialize database from scratch

# Code quality
just check                                # fmt + lint + typecheck
just fmt                                  # black + isort
just lint                                 # ruff + flake8
just lint-fix                             # Auto-fix lint issues
just typecheck                            # mypy

# Testing
just test                                 # All tests with coverage
just test-unit                            # Unit tests only
just test-integration                     # Integration tests only
just test-fast                            # Skip slow tests
just test-file tests/test_core_validation.py  # Single file
just test-cov                             # HTML coverage report

# Code health
just dead-code                            # Vulture: unused code detection
just complexity                           # Radon: cyclomatic complexity >= C
just maintainability                      # Radon: maintainability index B or worse
just complexity-report                    # Full complexity + xenon threshold gate
just duplicates                           # Pylint: copy-pasted code blocks
just srp                                  # SRP check: large files, complex functions, low maintainability
just coupling                             # Import density and most-imported modules
just loc                                  # Lines of code by directory

# Security
just security                             # Bandit security scanner
just audit-deps                           # pip-audit: dependency vulnerabilities

# Profiling & docs
just profile-mem <script>                 # Memory profiler
just docs-coverage                        # Interrogate: docstring coverage

# CI & meta
just ci                                   # Full pipeline: fmt-check, lint, typecheck, test, security, dead-code, audit-deps
just ci-quick                             # Quick: fmt-check, lint, test-fast
just audit                                # Full audit: security, deps, dead-code, duplicates, srp, complexity, docs
just pre-commit                           # All pre-commit hooks
just clean                                # Remove caches and build artifacts
```

### Installed CLI Entry Points

- `jjo-classify` → `src.processors.process_snapshot:main`
- `jjo-snapshot` → `src.processors.snapshot:main`
- `jjo-update-sec` → `src.processors.SEC_api_update:main`

## Architecture

### Pipeline Flow

```
SEC EDGAR / OSHA / Alpaca APIs
        ↓
   src/scrapers/        → BaseScraper ABC (WebScraper, BrowserScraper subclasses)
        ↓
   data/raw/            → CSVs, JSON, TXT (pipe-delimited SEC data)
        ↓
   src/database/        → SQLite via ConnectionManager (pooled, WAL mode, thread-safe)
   data/cache/sic_database.db
        ↓
   src/processors/      → SnapshotProcessor (main analysis engine)
        ↓
   data/processed/*.lis → Line-separated ticker symbols per SIC code
```

### Module Responsibilities

- **src/core/** — Infrastructure layer: Pydantic settings (`get_settings()` cached via `@lru_cache`), structured logging with rotation/color, retry decorators with circuit breaker, input validation/sanitization framework
- **src/scrapers/** — Data collection: abstract `BaseScraper` in `base.py` with `WebScraper` (HTTP) and `BrowserScraper` (Selenium) subclasses, produces `ScrapingResult` dataclasses
- **src/processors/** — Business logic: `SnapshotProcessor` (process_snapshot.py, ~663 lines) is the main analysis engine; `SEC_api_update.py` uses async/await with checkpoint/resume; `snapshot.py` fetches Alpaca market data
- **src/database/** — Storage: `ConnectionManager` handles pooling (max 5-10 connections), RLock thread safety, WAL mode, auto-retry; schema in `config/schema.sql`
- **src/utils/** — Helpers: SIC code extraction, format conversion, ticker operations

### Key Patterns

- **Configuration**: Pydantic `BaseSettings` classes in `src/core/settings.py` reading from environment variables. Sections: `APISettings`, `DatabaseSettings`, `ProcessingSettings`, `LoggingSettings`. Access via `get_settings()`.
- **Retry/Resilience**: `@retry` decorator and `CircuitBreaker` class in `src/core/retry.py` with configurable `BackoffStrategy` (exponential/linear/constant)
- **Validation**: Factory functions `create_company_validator()`, `create_sic_validator()` producing `DataValidator` instances. Standalone validators: `is_valid_sic_code()`, `is_valid_ticker_symbol()`, `is_valid_cik()`. `SanitizationLevel` enum (Basic/Standard/Strict).
- **Database**: Context manager pattern for transactions with auto-commit/rollback. `ConnectionStats` tracks metrics.
- **Logging**: `get_logger(__name__)` throughout, `@log_execution_time` and `@log_api_call` decorators, `LogContext` context manager

### Database Schema

Single `sic_codes` table with hierarchical SIC structure:
- `sic_code` (4-digit PK) → `group_code` (2-digit) → `division_code` (single char)
- Indexed on `group_code`, `division_code`, `sic_name` (case-insensitive)

## Configuration

### Required Environment Variables
```bash
export APCA_API_KEY_ID=...        # Alpaca API key (for market data)
export APCA_API_SECRET_KEY=...    # Alpaca API secret
```

See `.env.example` for a reference of all 47 configurable variables across API, database, processing, logging, and feature flag sections. Environment-specific YAML configs in `config/`.

### Key Paths
- Database: `data/cache/sic_database.db`
- Raw input: `data/raw/` (CSVs, JSON, TXT)
- Output: `data/processed/*.lis`
- Logs: `logs/`
- Schema: `config/schema.sql`

## API Rate Limits

- **SEC EDGAR**: 10 req/sec, requires `User-Agent` header (configured in settings)
- **OSHA scraping**: Selenium-based, 1-second delay between requests
- **Alpaca Markets**: Requires API credentials

## Code Style

- Black formatting (line-length=88), isort (profile=black)
- Google-style docstrings, enforced by flake8-docstrings and interrogate
- Type hints on all modern modules (mypy strict mode with overrides for third-party libs)
- Max cyclomatic complexity: 12
- Pre-commit hooks run: trailing-whitespace, black, isort, flake8, bandit, mypy, interrogate, autoflake
