"""
Migration Guide: Updating Existing Code to Use New Logging Configuration

This module provides examples and utilities to help migrate existing code
from basic logging configurations to the new centralized logging system.
"""

import re
from pathlib import Path
from typing import Dict, List


class LoggingMigrationHelper:
    """
    Helper class to assist with migrating existing logging code to the new configuration.
    """

    # Patterns to identify old logging configurations
    OLD_PATTERNS = {
        "basic_config": r"logging\.basicConfig\([^)]+\)",
        "get_logger": r"logging\.getLogger\(__name__\)",
        "file_handler": r"logging\.FileHandler\([^)]+\)",
        "stream_handler": r"logging\.StreamHandler\([^)]*\)",
        "formatter": r"logging\.Formatter\([^)]+\)",
        "set_level": r"logger\.setLevel\([^)]+\)",
        "add_handler": r"logger\.addHandler\([^)]+\)",
    }

    def __init__(self, project_root: str):
        """
        Initialize the migration helper.

        Args:
            project_root: Path to the project root directory
        """
        self.project_root = Path(project_root)

    def find_files_with_logging(self) -> List[Path]:
        """
        Find all Python files that contain logging imports.

        Returns:
            List of file paths that use logging
        """
        files_with_logging = []

        for py_file in self.project_root.rglob("*.py"):
            try:
                content = py_file.read_text(encoding="utf-8")
                if "import logging" in content or "from logging import" in content:
                    files_with_logging.append(py_file)
            except Exception as e:
                print(f"Error reading {py_file}: {e}")

        return files_with_logging

    def analyze_logging_usage(self, file_path: Path) -> Dict[str, List[str]]:
        """
        Analyze logging usage patterns in a file.

        Args:
            file_path: Path to the Python file

        Returns:
            Dictionary of found patterns and their matches
        """
        try:
            content = file_path.read_text(encoding="utf-8")
            found_patterns = {}

            for pattern_name, pattern in self.OLD_PATTERNS.items():
                matches = re.findall(pattern, content, re.MULTILINE)
                if matches:
                    found_patterns[pattern_name] = matches

            return found_patterns

        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return {}

    def generate_migration_report(self) -> str:
        """
        Generate a comprehensive migration report.

        Returns:
            Migration report as string
        """
        files_with_logging = self.find_files_with_logging()

        report = []
        report.append("LOGGING MIGRATION REPORT")
        report.append("=" * 50)
        report.append(f"Found {len(files_with_logging)} files with logging usage\n")

        for file_path in files_with_logging:
            relative_path = file_path.relative_to(self.project_root)
            patterns = self.analyze_logging_usage(file_path)

            if patterns:
                report.append(f"File: {relative_path}")
                report.append("-" * 40)

                for pattern_name, matches in patterns.items():
                    report.append(f"  {pattern_name}:")
                    for match in matches:
                        report.append(f"    {match}")

                report.append("")  # Empty line between files

        return "\n".join(report)

    def _add_import_suggestions(self, suggestions: list, component_type: str):
        """Add import change suggestions.

        Args:
            suggestions: List to append suggestions to
            component_type: Component type for logger
        """
        suggestions.append("1. IMPORT CHANGES:")
        suggestions.append("   Replace:")
        suggestions.append("   import logging")
        suggestions.append("   ")
        suggestions.append("   With:")
        if component_type:
            suggestions.append(f"   from src.core import get_{component_type}_logger")
        else:
            suggestions.append("   from src.core import get_logger")
        suggestions.append("")

    def _add_logger_init_suggestions(
        self, suggestions: list, patterns: dict, component_type: str, file_path: Path
    ):
        """Add logger initialization suggestions.

        Args:
            suggestions: List to append suggestions to
            patterns: Dictionary of found patterns
            component_type: Component type for logger
            file_path: Path to the file
        """
        suggestions.append("2. LOGGER INITIALIZATION:")
        suggestions.append("   Replace:")
        if "get_logger" in patterns:
            suggestions.append("   logger = logging.getLogger(__name__)")
        if "basic_config" in patterns:
            suggestions.append("   logging.basicConfig(...)")
        suggestions.append("   ")
        suggestions.append("   With:")
        if component_type:
            module_name = file_path.stem
            suggestions.append(
                f"   logger = get_{component_type}_logger('{module_name}')"
            )
        else:
            suggestions.append("   logger = get_logger(__name__)")
        suggestions.append("")

    def _add_handler_removal_suggestions(self, suggestions: list, patterns: dict):
        """Add handler removal suggestions.

        Args:
            suggestions: List to append suggestions to
            patterns: Dictionary of found patterns
        """
        suggestions.append("3. REMOVE MANUAL HANDLER CONFIGURATION:")
        if any(
            pattern in patterns
            for pattern in ["file_handler", "stream_handler", "formatter"]
        ):
            suggestions.append("   Remove all manual handler setup code:")
            for pattern_name in [
                "file_handler",
                "stream_handler",
                "formatter",
                "add_handler",
            ]:
                if pattern_name in patterns:
                    for match in patterns[pattern_name]:
                        suggestions.append(f"   - {match}")
        suggestions.append("")

    def _add_initialization_suggestions(self, suggestions: list):
        """Add application initialization suggestions.

        Args:
            suggestions: List to append suggestions to
        """
        suggestions.append("4. APPLICATION INITIALIZATION:")
        suggestions.append("   Add to your main application entry point:")
        suggestions.append("   from src.core import init_logging")
        suggestions.append("   init_logging(log_level='INFO', log_dir='logs')")
        suggestions.append("")

    def suggest_migration_for_file(self, file_path: Path) -> str:
        """
        Suggest migration steps for a specific file.

        Args:
            file_path: Path to the Python file

        Returns:
            Migration suggestions as string
        """
        relative_path = file_path.relative_to(self.project_root)
        patterns = self.analyze_logging_usage(file_path)

        suggestions = []
        suggestions.append(f"MIGRATION SUGGESTIONS FOR: {relative_path}")
        suggestions.append("=" * 60)

        if not patterns:
            suggestions.append(
                "No old logging patterns found. File may already be using new configuration."
            )
            return "\n".join(suggestions)

        # Determine component type from file path
        component_type = self._determine_component_type(file_path)

        # Add all suggestions
        self._add_import_suggestions(suggestions, component_type)
        self._add_logger_init_suggestions(
            suggestions, patterns, component_type, file_path
        )
        self._add_handler_removal_suggestions(suggestions, patterns)
        self._add_initialization_suggestions(suggestions)

        return "\n".join(suggestions)

    def _determine_component_type(self, file_path: Path) -> str:
        """
        Determine the component type based on file path.

        Args:
            file_path: Path to the file

        Returns:
            Component type name or empty string
        """
        path_parts = file_path.parts

        component_map = {
            "scrapers": "scraper",
            "processors": "processor",
            "database": "database",
            "api": "api",
            "utils": "utils",
        }

        for part in path_parts:
            if part in component_map:
                return component_map[part]

        return ""


def show_migration_examples():
    """Show before/after examples for common migration scenarios."""

    examples = """
LOGGING MIGRATION EXAMPLES
==========================

1. BASIC LOGGER SETUP
---------------------

BEFORE:
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

AFTER:
```python
from src.core import get_logger, init_logging

# Initialize once in your main application
init_logging(log_level='INFO', log_dir='logs')

# Use in any module
logger = get_logger(__name__)
```

2. COMPONENT-SPECIFIC LOGGER
----------------------------

BEFORE:
```python
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

file_handler = logging.FileHandler('scraper.log')
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)
```

AFTER:
```python
from src.core import get_scraper_logger

# Automatically configured with appropriate handlers and formatting
logger = get_scraper_logger('osha_scraper')
```

3. MULTIPLE LOGGERS IN APPLICATION
----------------------------------

BEFORE:
```python
import logging

# Setup for each module separately
scraper_logger = logging.getLogger('scraper')
processor_logger = logging.getLogger('processor')
db_logger = logging.getLogger('database')

# Manual configuration for each...
```

AFTER:
```python
from src.core import setup_application_logging

# One-time setup for entire application
loggers = setup_application_logging(
    log_level='INFO',
    log_dir='logs'
)

# Access pre-configured loggers
scraper_logger = loggers['scrapers']
processor_logger = loggers['processors'] 
db_logger = loggers['database']
```

4. EXCEPTION LOGGING
--------------------

BEFORE:
```python
try:
    process_data()
except Exception as e:
    logger.error(f"Error: {e}")
```

AFTER:
```python
try:
    process_data()
except Exception:
    logger.exception("Failed to process data")  # Automatically includes traceback
```

5. STRUCTURED LOGGING
---------------------

BEFORE:
```python
logger.info(f"Processing batch {batch_id} with {count} records")
```

AFTER:
```python
# Text format (default)
logger.info("Processing batch", extra={
    'batch_id': batch_id,
    'record_count': count,
    'component': 'processor'
})

# Or initialize with JSON format for structured logs
init_logging(format_type='json')
```

6. ENVIRONMENT-BASED CONFIGURATION
----------------------------------

BEFORE:
```python
import os
log_level = os.getenv('LOG_LEVEL', 'INFO')
logging.basicConfig(level=getattr(logging, log_level))
```

AFTER:
```python
# Automatically reads LOG_LEVEL, LOG_DIR, LOG_FORMAT environment variables
from src.core import init_logging
init_logging()  # Uses environment variables if available
```

MIGRATION CHECKLIST
===================

□ 1. Update imports in all modules
□ 2. Initialize logging in main application entry point
□ 3. Replace manual logger configurations with component-specific loggers
□ 4. Remove manual handler and formatter setup code
□ 5. Update exception handling to use logger.exception()
□ 6. Set environment variables for configuration (optional)
□ 7. Test logging output in different environments
□ 8. Update documentation to reflect new logging approach

BENEFITS OF NEW CONFIGURATION
=============================

✓ Centralized configuration management
✓ Automatic file rotation and cleanup
✓ Component-specific log files
✓ Consistent formatting across application
✓ Environment-based configuration
✓ JSON logging support for log aggregation
✓ Better error handling and fallbacks
✓ Reduced boilerplate code
✓ Production-ready settings out of the box
"""

    print(examples)


def main():
    """
    Main function to run migration analysis and show examples.
    """
    print("JJO Industry Classification - Logging Migration Guide")
    print("=" * 60)

    # Show examples
    show_migration_examples()

    # Analyze current project (if run from project directory)
    try:
        project_root = Path(__file__).parent.parent.parent
        migration_helper = LoggingMigrationHelper(str(project_root))

        print("\nCURRENT PROJECT ANALYSIS")
        print("=" * 30)

        report = migration_helper.generate_migration_report()
        print(report)

    except Exception as e:
        print(f"Could not analyze current project: {e}")
        print("Run this script from the project root for project-specific analysis.")


if __name__ == "__main__":
    main()
