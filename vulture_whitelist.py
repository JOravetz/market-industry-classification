"""Vulture whitelist - suppress false positives for dataclass/Pydantic fields and framework-invoked methods."""

# ── Dataclass/Pydantic model fields (config.py + config_schema.py) ───────────
# These are configuration attributes accessed by name at runtime.
STAGING
max_overflow
pool_timeout
pool_recycle
echo
echo_pool
sec_api_key
sec_base_url
sec_rate_limit
osha_base_url
request_timeout
retry_backoff_factor
selenium_timeout
selenium_implicit_wait
selenium_page_load_timeout
selenium_headless
selenium_window_size
requests_timeout
requests_max_retries
requests_backoff_factor
respect_robots_txt
concurrent_requests
delay_between_requests
max_workers
memory_limit_mb
enable_caching
cache_ttl_seconds
max_file_size_mb
console_output
allowed_hosts
max_request_size_mb
rate_limit_per_minute
testing
api
security
project_name

# ── Pydantic model class (config_schema.py) ──────────────────────────────────
ConfigSchema

# ── Pydantic @validator functions (config_schema.py) ─────────────────────────
# Invoked automatically by Pydantic during model validation.
validate_database_url
validate_api_key
validate_window_size
validate_temp_dir
validate_log_level
validate_log_file_path
validate_allowed_hosts
validate_encryption_key
validate_environment_settings

# ── Pydantic BaseSettings fields and Config classes (settings.py) ────────────
Config
model_config
extra
case_sensitive
alpaca_api_key_id
alpaca_api_secret_key
alpaca_base_url
sec_user_agent
osha_scrape_delay
enable_connection_pooling
default_input_dir
default_output_dir
enable_async_processing
cache_ttl

# ── Pydantic @validator functions (settings.py) ──────────────────────────────
ensure_database_dir_exists
ensure_dirs_exist
ensure_log_dir_exists

# ── SQLite row_factory assignments ───────────────────────────────────────────
row_factory

# ── Internal tracking attributes (connection_manager.py) ─────────────────────
last_used
query_count
idle

# ── Dataclass fields (extract_sic_data.py) ───────────────────────────────────
id
updated_at

# ── Config dataclass fields (enhanced_snapshot.py) ───────────────────────────
volume_acceleration_threshold
extreme_zscore
sector_momentum_weight
industry_correlation_weight
peer_comparison_weight

# ── Class attributes in scrapers/processors ──────────────────────────────────
max_redirects
items_extracted
required_fields

# ── Logging class constant (logging_config.py) ───────────────────────────────
DEFAULT_FORMAT_TYPE

# ── Test-covered utility functions (validation.py) ───────────────────────────
validate_list
sanitize_numeric
is_valid_url
is_valid_file_path
is_valid_date
create_sic_validator
create_company_validator
