#!/usr/bin/env python3
"""
Configuration CLI Tool for JJO Industry Classification

This CLI tool provides commands for managing configuration files,
validating configurations, and working with environment-specific settings.

Usage:
    python -m src.core.config_cli --help
    python -m src.core.config_cli validate config.yaml
    python -m src.core.config_cli create --environment production
    python -m src.core.config_cli show --environment development
"""

import json
import logging
import os
import sys
from pathlib import Path

import click
from tabulate import tabulate

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.config import ConfigManager, initialize_config  # noqa: E402
from src.core.config_schema import (  # noqa: E402
    ConfigSchema,
    create_default_config_file,
)
from src.core.config_utils import (  # noqa: E402
    get_config_summary,
    get_environment_from_various_sources,
    load_config_for_environment,
    validate_api_keys,
    validate_config_file,
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.pass_context
def cli(ctx, verbose):
    """JJO Industry Classification Configuration Manager."""
    ctx.ensure_object(dict)
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)


@cli.command()
@click.argument("config_file", type=click.Path(exists=True))
def validate(config_file):
    """Validate a configuration file."""
    click.echo(f"Validating configuration file: {config_file}")

    try:
        is_valid = validate_config_file(config_file)
        if is_valid:
            click.echo(click.style("✓ Configuration file is valid", fg="green"))

            # Load and show summary
            config_path = Path(config_file)
            config = ConfigSchema.from_file(config_path)

            click.echo("\nConfiguration Summary:")
            summary_table = [
                ["Environment", config.environment],
                ["Debug Mode", config.debug],
                ["Database Type", config.database.url.split("://")[0]],
                ["Log Level", config.logging.level],
                ["Has SEC API Key", bool(config.api.sec_api_key)],
            ]
            click.echo(
                tabulate(summary_table, headers=["Setting", "Value"], tablefmt="grid")
            )

        else:
            click.echo(click.style("✗ Configuration file is invalid", fg="red"))
            sys.exit(1)

    except Exception as e:
        click.echo(click.style(f"✗ Error validating configuration: {e}", fg="red"))
        sys.exit(1)


@cli.command()
@click.option(
    "--environment",
    "-e",
    type=click.Choice(["development", "testing", "staging", "production"]),
    help="Environment to create configuration for",
)
@click.option("--output", "-o", type=click.Path(), help="Output file path")
@click.option(
    "--format",
    "-f",
    type=click.Choice(["yaml", "json"]),
    default="yaml",
    help="Configuration file format",
)
@click.option("--force", is_flag=True, help="Overwrite existing file")
def create(environment, output, format, force):
    """Create a new configuration file."""
    if not environment:
        environment = click.prompt(
            "Environment",
            type=click.Choice(["development", "testing", "staging", "production"]),
            default="development",
        )

    if not output:
        output = f"config/{environment}.{format}"

    output_path = Path(output)

    # Check if file exists
    if output_path.exists() and not force:
        if not click.confirm(f"File {output_path} already exists. Overwrite?"):
            click.echo("Aborted.")
            return

    # Create directory if needed
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # Create default configuration for environment
        create_default_config_file(output_path, format)

        # Load and customize for environment
        config = ConfigSchema.from_file(output_path)
        config.environment = environment

        # Environment-specific adjustments
        if environment == "production":
            config.debug = False
            config.logging.level = "WARNING"
            config.database.echo = False
            config.scraping.selenium_headless = True
        elif environment == "development":
            config.debug = True
            config.logging.level = "DEBUG"
            config.database.echo = True
        elif environment == "testing":
            config.testing = True
            config.debug = True
            config.database.url = "sqlite:///:memory:"
            config.logging.level = "ERROR"

        # Save customized configuration
        config.to_file(output_path, format)

        click.echo(
            click.style(
                f"✓ Created {environment} configuration: {output_path}", fg="green"
            )
        )

    except Exception as e:
        click.echo(click.style(f"✗ Error creating configuration: {e}", fg="red"))
        sys.exit(1)


@cli.command()
@click.option(
    "--environment",
    "-e",
    type=click.Choice(["development", "testing", "staging", "production"]),
    help="Environment to show configuration for",
)
@click.option(
    "--config-file",
    "-c",
    type=click.Path(exists=True),
    help="Specific configuration file to show",
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["table", "json", "yaml"]),
    default="table",
    help="Output format",
)
def show(environment, config_file, format):
    """Show current configuration."""
    try:
        if config_file:
            config = ConfigSchema.from_file(config_file)
            config_source = f"file: {config_file}"
        elif environment:
            config_manager = ConfigManager(environment=environment)
            config = config_manager.get_config()
            config_source = f"environment: {environment}"
        else:
            # Use current environment
            current_env = get_environment_from_various_sources()
            config = load_config_for_environment(current_env)
            config_source = f"detected environment: {current_env}"

        click.echo(f"Configuration ({config_source}):")
        click.echo("=" * 50)

        if format == "json":
            if hasattr(config, "dict"):
                config_dict = config.dict()
            else:
                config_dict = {
                    "environment": config.environment,
                    "debug": config.debug,
                    "testing": config.testing,
                    "database": {
                        "url": config.database.url,
                        "pool_size": config.database.pool_size,
                        "echo": config.database.echo,
                    },
                    "api": {
                        "sec_base_url": str(config.api.sec_base_url),
                        "has_sec_api_key": bool(config.api.sec_api_key),
                        "request_timeout": config.api.request_timeout,
                    },
                    "logging": {
                        "level": config.logging.level,
                        "file_path": config.logging.file_path,
                        "console_output": config.logging.console_output,
                    },
                }
            click.echo(json.dumps(config_dict, indent=2))

        elif format == "yaml":
            import yaml

            if hasattr(config, "dict"):
                config_dict = config.dict()
            else:
                config_dict = get_config_summary(config)
            click.echo(yaml.dump(config_dict, default_flow_style=False, indent=2))

        else:  # table format
            summary = get_config_summary(config)
            table_data = []

            for key, value in summary.items():
                # Format key nicely
                formatted_key = key.replace("_", " ").title()
                table_data.append([formatted_key, str(value)])

            click.echo(
                tabulate(table_data, headers=["Setting", "Value"], tablefmt="grid")
            )

    except Exception as e:
        click.echo(click.style(f"✗ Error showing configuration: {e}", fg="red"))
        sys.exit(1)


def _load_test_config(environment, config_file):
    """Load configuration for testing.

    Args:
        environment: Environment name
        config_file: Path to config file

    Returns:
        Loaded configuration object
    """
    if config_file:
        click.echo(f"Loading configuration from file: {config_file}")
        return ConfigSchema.from_file(config_file)
    elif environment:
        click.echo(f"Loading configuration for environment: {environment}")
        return load_config_for_environment(environment)
    else:
        click.echo("Loading default configuration...")
        return initialize_config()


def _test_api_configuration(config):
    """Test API key configuration.

    Args:
        config: Configuration object
    """
    click.echo("Testing API configuration...")
    api_validation = validate_api_keys(config)

    for service, is_valid in api_validation.items():
        status = "✓" if is_valid else "✗"
        color = "green" if is_valid else "yellow"
        click.echo(
            click.style(
                f"  {status} {service}: {'Valid' if is_valid else 'Not configured'}",
                fg=color,
            )
        )


def _test_database_configuration(config):
    """Test database configuration.

    Args:
        config: Configuration object
    """
    click.echo("Testing database configuration...")
    db_url = config.database.url
    if db_url:
        click.echo(click.style(f"  ✓ Database URL: {db_url}", fg="green"))
    else:
        click.echo(click.style("  ✗ Database URL not configured", fg="red"))


def _test_logging_configuration(config):
    """Test logging configuration.

    Args:
        config: Configuration object
    """
    click.echo("Testing logging configuration...")
    if config.logging.file_path:
        log_path = Path(config.logging.file_path)
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            click.echo(
                click.style(
                    f"  ✓ Log directory accessible: {log_path.parent}", fg="green"
                )
            )
        except Exception as e:
            click.echo(click.style(f"  ✗ Log directory error: {e}", fg="red"))


@cli.command()
@click.option(
    "--environment",
    "-e",
    type=click.Choice(["development", "testing", "staging", "production"]),
    help="Environment to test",
)
@click.option(
    "--config-file",
    "-c",
    type=click.Path(exists=True),
    help="Specific configuration file to test",
)
def test(environment, config_file):
    """Test configuration loading and validation."""
    click.echo("Testing configuration...")

    try:
        # Test configuration loading
        config = _load_test_config(environment, config_file)
        click.echo(click.style("✓ Configuration loaded successfully", fg="green"))

        # Test various configuration aspects
        _test_api_configuration(config)
        _test_database_configuration(config)
        _test_logging_configuration(config)

        click.echo(click.style("\n✓ Configuration test completed", fg="green"))

    except Exception as e:
        click.echo(click.style(f"✗ Configuration test failed: {e}", fg="red"))
        sys.exit(1)


@cli.command()
def env():
    """Show environment information."""
    click.echo("Environment Information:")
    click.echo("=" * 30)

    # Current environment
    current_env = get_environment_from_various_sources()
    click.echo(f"Detected Environment: {current_env}")

    # Environment variables
    env_vars = [
        "JJO_ENVIRONMENT",
        "JJO_DATABASE_URL",
        "JJO_SEC_API_KEY",
        "JJO_LOG_LEVEL",
        "JJO_BATCH_SIZE",
    ]

    click.echo("\nRelevant Environment Variables:")
    env_table = []
    for var in env_vars:
        value = os.getenv(var)
        if var == "JJO_SEC_API_KEY" and value:
            value = "***" + value[-4:] if len(value) > 4 else "***"
        env_table.append([var, value or "(not set)"])

    click.echo(tabulate(env_table, headers=["Variable", "Value"], tablefmt="grid"))

    # Configuration files
    config_dir = Path("config")
    if config_dir.exists():
        click.echo(f"\nConfiguration Files in {config_dir}:")
        config_files = (
            list(config_dir.glob("*.yaml"))
            + list(config_dir.glob("*.yml"))
            + list(config_dir.glob("*.json"))
        )
        if config_files:
            for config_file in sorted(config_files):
                click.echo(f"  - {config_file}")
        else:
            click.echo("  No configuration files found")
    else:
        click.echo(f"\nConfiguration directory {config_dir} does not exist")


if __name__ == "__main__":
    cli()
