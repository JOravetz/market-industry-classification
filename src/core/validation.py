"""
Input validation and data sanitization utilities.

This module provides comprehensive validation and sanitization functions
for ensuring data integrity and security throughout the application.
"""

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from .logger import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Raised when validation fails."""

    def __init__(self, message: str, field: Optional[str] = None, value: Any = None):
        super().__init__(message)
        self.field = field
        self.value = value


class SanitizationLevel(Enum):
    """Level of data sanitization to apply."""

    BASIC = "basic"  # Basic cleaning (whitespace, empty strings)
    STANDARD = "standard"  # Standard cleaning + HTML escaping
    STRICT = "strict"  # Strict cleaning + validation


@dataclass
class ValidationRule:
    """Represents a validation rule for a field."""

    field_name: str
    validator: Callable[[Any], bool]
    error_message: str
    required: bool = True
    sanitizer: Optional[Callable[[Any], Any]] = None


class DataValidator:
    """
    Flexible data validation system with custom rules.

    Example:
        validator = DataValidator()
        validator.add_rule("sic_code", is_valid_sic_code, "Invalid SIC code format")
        validator.add_rule("ticker", is_valid_ticker, "Invalid ticker symbol")

        result = validator.validate({"sic_code": "2834", "ticker": "AAPL"})
    """

    def __init__(self):
        self.rules: Dict[str, ValidationRule] = {}
        self.logger = get_logger(f"{__name__}.{self.__class__.__name__}")

    def add_rule(
        self,
        field_name: str,
        validator: Callable[[Any], bool],
        error_message: str,
        required: bool = True,
        sanitizer: Optional[Callable[[Any], Any]] = None,
    ):
        """
        Add a validation rule.

        Args:
            field_name: Name of the field to validate
            validator: Function that returns True if value is valid
            error_message: Error message if validation fails
            required: Whether the field is required
            sanitizer: Optional function to sanitize the value before validation
        """
        self.rules[field_name] = ValidationRule(
            field_name=field_name,
            validator=validator,
            error_message=error_message,
            required=required,
            sanitizer=sanitizer,
        )

    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate data against all rules.

        Args:
            data: Dictionary of data to validate

        Returns:
            Sanitized and validated data

        Raises:
            ValidationError: If validation fails
        """
        validated_data = {}
        errors = []

        # Check for required fields
        for field_name, rule in self.rules.items():
            if rule.required and field_name not in data:
                errors.append(f"Required field '{field_name}' is missing")

        # Validate each field
        for field_name, value in data.items():
            if field_name in self.rules:
                rule = self.rules[field_name]

                try:
                    # Apply sanitization if provided
                    if rule.sanitizer:
                        value = rule.sanitizer(value)

                    # Validate
                    if not rule.validator(value):
                        errors.append(
                            f"{rule.error_message} (field: {field_name}, value: {value})"
                        )
                    else:
                        validated_data[field_name] = value

                except Exception as e:
                    errors.append(f"Validation error for {field_name}: {str(e)}")
            else:
                # Field not in rules, pass through (with warning)
                self.logger.warning(f"No validation rule for field: {field_name}")
                validated_data[field_name] = value

        if errors:
            raise ValidationError(f"Validation failed: {'; '.join(errors)}")

        return validated_data

    def validate_list(self, data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Validate a list of data dictionaries.

        Args:
            data_list: List of dictionaries to validate

        Returns:
            List of validated dictionaries (invalid ones are filtered out)
        """
        validated_list = []

        for i, data in enumerate(data_list):
            try:
                validated_data = self.validate(data)
                validated_list.append(validated_data)
            except ValidationError as e:
                self.logger.warning(f"Validation failed for item {i}: {str(e)}")

        self.logger.info(f"Validated {len(validated_list)}/{len(data_list)} records")

        return validated_list


# Sanitization functions
def _apply_basic_sanitization(text: str) -> str:
    """Apply basic sanitization: unicode normalization and control character removal.

    Args:
        text: Input text to sanitize

    Returns:
        Sanitized text
    """
    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)

    # Remove control characters except whitespace
    text = "".join(
        char
        for char in text
        if not unicodedata.category(char).startswith("C") or char.isspace()
    )

    # Normalize whitespace
    text = " ".join(text.split())
    return text


def _apply_standard_sanitization(text: str) -> str:
    """Apply standard sanitization: basic sanitization plus HTML escaping.

    Args:
        text: Input text to sanitize

    Returns:
        Sanitized text
    """
    import html

    text = _apply_basic_sanitization(text)
    text = html.escape(text)
    return text


def _apply_strict_sanitization(text: str) -> str:
    """Apply strict sanitization: standard sanitization plus dangerous character removal.

    Args:
        text: Input text to sanitize

    Returns:
        Sanitized text
    """
    text = _apply_standard_sanitization(text)

    # Remove potentially dangerous characters
    dangerous_chars = "<>\"';(){}[]"
    text = "".join(char for char in text if char not in dangerous_chars)
    return text


def _apply_character_filtering(text: str, allowed_chars: Set[str]) -> str:
    """Apply character filtering to keep only allowed characters.

    Args:
        text: Input text
        allowed_chars: Set of allowed characters

    Returns:
        Filtered text
    """
    text = text.lower()
    text = "".join(char for char in text if char in allowed_chars)
    return text


def _apply_length_limit(text: str, max_length: int) -> str:
    """Apply length limit to text.

    Args:
        text: Input text
        max_length: Maximum allowed length

    Returns:
        Truncated text
    """
    if len(text) > max_length:
        text = text[:max_length].rstrip()
    return text


def sanitize_string(
    value: Any,
    level: SanitizationLevel = SanitizationLevel.STANDARD,
    max_length: Optional[int] = None,
    allowed_chars: Optional[Set[str]] = None,
) -> Optional[str]:
    """
    Sanitize string input with configurable cleaning levels.

    Args:
        value: Input value to sanitize
        level: Level of sanitization to apply
        max_length: Maximum allowed length
        allowed_chars: Set of allowed characters (if provided, others are removed)

    Returns:
        Sanitized string or None if input is invalid
    """
    if value is None:
        return None

    # Convert to string
    text = str(value).strip()

    if not text:
        return None

    # Apply sanitization based on level
    if level == SanitizationLevel.BASIC:
        text = _apply_basic_sanitization(text)
    elif level == SanitizationLevel.STANDARD:
        text = _apply_standard_sanitization(text)
    elif level == SanitizationLevel.STRICT:
        text = _apply_strict_sanitization(text)

    # Apply character filtering if provided
    if allowed_chars:
        text = _apply_character_filtering(text, allowed_chars)

    # Apply length limit if provided
    if max_length:
        text = _apply_length_limit(text, max_length)

    return text if text else None


def sanitize_numeric(
    value: Any, min_value: Optional[float] = None, max_value: Optional[float] = None
) -> Optional[float]:
    """
    Sanitize numeric input.

    Args:
        value: Input value to sanitize
        min_value: Minimum allowed value
        max_value: Maximum allowed value

    Returns:
        Sanitized numeric value or None if invalid
    """
    if value is None:
        return None

    try:
        # Handle string representations
        if isinstance(value, str):
            value = value.strip().replace(",", "")  # Remove commas
            if not value:
                return None

        # Convert to float
        num_value = float(value)

        # Check bounds
        if min_value is not None and num_value < min_value:
            return None
        if max_value is not None and num_value > max_value:
            return None

        return num_value

    except (ValueError, TypeError):
        return None


# Validation functions for common data types
def is_valid_sic_code(value: Any) -> bool:
    """
    Validate SIC code format.

    Args:
        value: Value to validate

    Returns:
        True if valid SIC code
    """
    if not value:
        return False

    sic_str = str(value).strip()

    # SIC codes are 4-digit numbers
    if not re.match(r"^\d{4}$", sic_str):
        return False

    # Check valid range (0100-9999, Division A Agriculture starts at 0100)
    sic_num = int(sic_str)
    return 100 <= sic_num <= 9999


def is_valid_ticker_symbol(value: Any) -> bool:
    """
    Validate stock ticker symbol format.

    Args:
        value: Value to validate

    Returns:
        True if valid ticker symbol
    """
    if not value:
        return False

    ticker = str(value).strip().upper()

    # Ticker symbols: 1-5 uppercase letters, optionally followed by a dot and 1-2 characters
    return bool(re.match(r"^[A-Z]{1,5}(\.[A-Z]{1,2})?$", ticker))


def is_valid_cik(value: Any) -> bool:
    """
    Validate CIK (Central Index Key) format.

    Args:
        value: Value to validate

    Returns:
        True if valid CIK
    """
    if not value:
        return False

    cik_str = str(value).strip()

    # CIK is a numeric string, 1-10 digits
    if not re.match(r"^\d{1,10}$", cik_str):
        return False

    # CIK should not be all zeros
    return cik_str != "0" * len(cik_str)


def is_valid_company_name(value: Any) -> bool:
    """
    Validate company name format.

    Args:
        value: Value to validate

    Returns:
        True if valid company name
    """
    if not value:
        return False

    name = str(value).strip()

    # Company name should be 2-200 characters, contain letters
    if not (2 <= len(name) <= 200):
        return False

    # Must contain at least one letter
    if not re.search(r"[a-zA-Z]", name):
        return False

    # Should not be all special characters
    alphanumeric_count = sum(1 for char in name if char.isalnum())
    return alphanumeric_count >= 2


def is_valid_url(value: Any) -> bool:
    """
    Validate URL format.

    Args:
        value: Value to validate

    Returns:
        True if valid URL
    """
    if not value:
        return False

    url = str(value).strip()

    # Basic URL validation
    url_pattern = re.compile(
        r"^https?://"  # http:// or https://
        r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"  # domain...
        r"localhost|"  # localhost...
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"  # ...or ip
        r"(?::\d+)?"  # optional port
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )

    return bool(url_pattern.match(url))


def is_valid_file_path(value: Any, must_exist: bool = False) -> bool:
    """
    Validate file path format.

    Args:
        value: Value to validate
        must_exist: Whether the file must exist

    Returns:
        True if valid file path
    """
    if not value:
        return False

    try:
        path = Path(str(value).strip())

        # Check for path injection attempts
        path_str = str(path)
        if ".." in path_str or path_str.startswith("/"):
            return False

        # Check if file exists if required
        if must_exist:
            return path.exists()

        return True

    except (ValueError, OSError):
        return False


def is_valid_date(value: Any, date_format: str = "%Y-%m-%d") -> bool:
    """
    Validate date format.

    Args:
        value: Value to validate
        date_format: Expected date format

    Returns:
        True if valid date
    """
    if not value:
        return False

    try:
        if isinstance(value, datetime):
            return True

        datetime.strptime(str(value).strip(), date_format)
        return True

    except (ValueError, TypeError):
        return False


# Pre-configured validators for common use cases
def create_sic_validator() -> DataValidator:
    """Create a validator for SIC-related data."""
    validator = DataValidator()

    validator.add_rule(
        "sic_code",
        is_valid_sic_code,
        "Invalid SIC code format (must be 4 digits)",
        required=True,
        sanitizer=lambda x: str(x).strip().zfill(4) if x else None,
    )

    validator.add_rule(
        "sic_description",
        lambda x: is_valid_company_name(x),
        "Invalid SIC description",
        required=False,
        sanitizer=lambda x: sanitize_string(
            x, SanitizationLevel.STANDARD, max_length=500
        ),
    )

    return validator


def create_company_validator() -> DataValidator:
    """Create a validator for company data."""
    validator = DataValidator()

    validator.add_rule(
        "cik",
        is_valid_cik,
        "Invalid CIK format",
        required=True,
        sanitizer=lambda x: str(x).strip().zfill(10) if x else None,
    )

    validator.add_rule(
        "company_name",
        is_valid_company_name,
        "Invalid company name",
        required=True,
        sanitizer=lambda x: sanitize_string(
            x, SanitizationLevel.STANDARD, max_length=200
        ),
    )

    validator.add_rule(
        "ticker",
        is_valid_ticker_symbol,
        "Invalid ticker symbol format",
        required=False,
        sanitizer=lambda x: str(x).strip().upper() if x else None,
    )

    validator.add_rule(
        "sic_code",
        is_valid_sic_code,
        "Invalid SIC code format",
        required=False,
        sanitizer=lambda x: str(x).strip().zfill(4) if x else None,
    )

    return validator


def create_url_validator() -> DataValidator:
    """Create a validator for URL data."""
    validator = DataValidator()

    validator.add_rule(
        "url",
        is_valid_url,
        "Invalid URL format",
        required=True,
        sanitizer=lambda x: str(x).strip() if x else None,
    )

    return validator
