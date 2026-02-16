"""
Unit tests for core validation functionality.
"""

import pytest

from src.core.validation import (
    DataValidator,
    SanitizationLevel,
    ValidationError,
    create_company_validator,
    create_sic_validator,
    is_valid_cik,
    is_valid_company_name,
    is_valid_date,
    is_valid_file_path,
    is_valid_sic_code,
    is_valid_ticker_symbol,
    is_valid_url,
    sanitize_numeric,
    sanitize_string,
)


class TestSanitizationFunctions:
    """Test sanitization functions."""

    def test_sanitize_string_basic(self):
        """Test basic string sanitization."""
        assert (
            sanitize_string("  hello world  ", SanitizationLevel.BASIC) == "hello world"
        )
        assert sanitize_string("", SanitizationLevel.BASIC) is None
        assert sanitize_string(None, SanitizationLevel.BASIC) is None
        assert sanitize_string("   ", SanitizationLevel.BASIC) is None

    def test_sanitize_string_standard(self):
        """Test standard string sanitization with HTML escaping."""
        assert (
            sanitize_string("<script>alert('xss')</script>", SanitizationLevel.STANDARD)
            == "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;"
        )
        assert (
            sanitize_string("normal text", SanitizationLevel.STANDARD) == "normal text"
        )

    def test_sanitize_string_strict(self):
        """Test strict string sanitization."""
        result = sanitize_string("hello<>world", SanitizationLevel.STRICT)
        assert "<" not in result
        assert ">" not in result
        assert "hello" in result
        assert "world" in result

    def test_sanitize_string_max_length(self):
        """Test string length limiting."""
        long_string = "a" * 100
        result = sanitize_string(long_string, max_length=50)
        assert len(result) == 50

    def test_sanitize_string_allowed_chars(self):
        """Test character filtering."""
        allowed_chars = set("abcdefghijklmnopqrstuvwxyz ")
        result = sanitize_string("Hello123World!", allowed_chars=allowed_chars)
        assert result == "helloworld"

    def test_sanitize_numeric(self):
        """Test numeric sanitization."""
        assert sanitize_numeric("123.45") == 123.45
        assert sanitize_numeric("1,234.56") == 1234.56
        assert sanitize_numeric("invalid") is None
        assert sanitize_numeric("") is None
        assert sanitize_numeric(None) is None

    def test_sanitize_numeric_bounds(self):
        """Test numeric bounds checking."""
        assert sanitize_numeric(50, min_value=0, max_value=100) == 50
        assert sanitize_numeric(-10, min_value=0, max_value=100) is None
        assert sanitize_numeric(150, min_value=0, max_value=100) is None


class TestValidationFunctions:
    """Test individual validation functions."""

    def test_is_valid_sic_code(self):
        """Test SIC code validation."""
        # Valid SIC codes
        assert is_valid_sic_code("2834") is True
        assert is_valid_sic_code("7372") is True
        assert is_valid_sic_code(2834) is True

        # Invalid SIC codes
        assert is_valid_sic_code("123") is False  # Too short
        assert is_valid_sic_code("12345") is False  # Too long
        assert is_valid_sic_code("abcd") is False  # Non-numeric
        assert is_valid_sic_code("") is False  # Empty
        assert is_valid_sic_code(None) is False  # None
        assert is_valid_sic_code("0999") is True  # Agriculture/Forestry division
        assert is_valid_sic_code("0099") is False  # Out of range (below 0100)

    def test_is_valid_ticker_symbol(self):
        """Test ticker symbol validation."""
        # Valid tickers
        assert is_valid_ticker_symbol("AAPL") is True
        assert is_valid_ticker_symbol("MSFT") is True
        assert is_valid_ticker_symbol("BRK.A") is True
        assert is_valid_ticker_symbol("BRK.B") is True
        assert is_valid_ticker_symbol("A") is True

        # Invalid tickers
        assert is_valid_ticker_symbol("TOOLONG") is False  # Too long
        assert is_valid_ticker_symbol("123") is False  # Numbers only
        assert is_valid_ticker_symbol("AA.ABC") is False  # Too many chars after dot
        assert is_valid_ticker_symbol("") is False  # Empty
        assert is_valid_ticker_symbol(None) is False  # None

    def test_is_valid_cik(self):
        """Test CIK validation."""
        # Valid CIKs
        assert is_valid_cik("1234567890") is True
        assert is_valid_cik("123456") is True
        assert is_valid_cik(1234567890) is True

        # Invalid CIKs
        assert is_valid_cik("12345678901") is False  # Too long
        assert is_valid_cik("abc123") is False  # Contains letters
        assert is_valid_cik("0000000000") is False  # All zeros
        assert is_valid_cik("") is False  # Empty
        assert is_valid_cik(None) is False  # None

    def test_is_valid_company_name(self):
        """Test company name validation."""
        # Valid names
        assert is_valid_company_name("Apple Inc.") is True
        assert is_valid_company_name("Microsoft Corporation") is True
        assert is_valid_company_name("3M Company") is True

        # Invalid names
        assert is_valid_company_name("A") is False  # Too short
        assert is_valid_company_name("123") is False  # No letters
        assert is_valid_company_name("!@#$") is False  # Only special chars
        assert is_valid_company_name("") is False  # Empty
        assert is_valid_company_name(None) is False  # None
        assert is_valid_company_name("x" * 201) is False  # Too long

    def test_is_valid_url(self):
        """Test URL validation."""
        # Valid URLs
        assert is_valid_url("https://www.example.com") is True
        assert is_valid_url("http://localhost:8080") is True
        assert is_valid_url("https://api.sec.gov/data") is True

        # Invalid URLs
        assert is_valid_url("not-a-url") is False
        assert is_valid_url("ftp://example.com") is False  # Wrong protocol
        assert is_valid_url("") is False
        assert is_valid_url(None) is False

    def test_is_valid_file_path(self):
        """Test file path validation."""
        # Valid paths
        assert is_valid_file_path("data/file.txt") is True
        assert is_valid_file_path("folder/subfolder/file.csv") is True

        # Invalid paths
        assert is_valid_file_path("../../../etc/passwd") is False  # Path traversal
        assert is_valid_file_path("/absolute/path") is False  # Absolute path
        assert is_valid_file_path("") is False
        assert is_valid_file_path(None) is False

    def test_is_valid_date(self):
        """Test date validation."""
        # Valid dates
        assert is_valid_date("2023-12-25") is True
        assert is_valid_date("2023-01-01") is True

        # Invalid dates
        assert is_valid_date("2023-13-01") is False  # Invalid month
        assert is_valid_date("2023-02-30") is False  # Invalid day
        assert is_valid_date("not-a-date") is False
        assert is_valid_date("") is False
        assert is_valid_date(None) is False


class TestDataValidator:
    """Test the DataValidator class."""

    def test_add_rule(self):
        """Test adding validation rules."""
        validator = DataValidator()
        validator.add_rule("test_field", lambda x: x == "valid", "Test error")

        assert "test_field" in validator.rules
        assert validator.rules["test_field"].field_name == "test_field"
        assert validator.rules["test_field"].error_message == "Test error"

    def test_validate_success(self):
        """Test successful validation."""
        validator = DataValidator()
        validator.add_rule("sic_code", is_valid_sic_code, "Invalid SIC")
        validator.add_rule(
            "ticker", is_valid_ticker_symbol, "Invalid ticker", required=False
        )

        data = {"sic_code": "2834", "ticker": "AAPL"}
        result = validator.validate(data)

        assert result["sic_code"] == "2834"
        assert result["ticker"] == "AAPL"

    def test_validate_failure(self):
        """Test validation failure."""
        validator = DataValidator()
        validator.add_rule("sic_code", is_valid_sic_code, "Invalid SIC")

        data = {"sic_code": "invalid"}

        with pytest.raises(ValidationError) as exc_info:
            validator.validate(data)

        assert "Invalid SIC" in str(exc_info.value)

    def test_validate_missing_required_field(self):
        """Test validation with missing required field."""
        validator = DataValidator()
        validator.add_rule("sic_code", is_valid_sic_code, "Invalid SIC", required=True)

        data = {"other_field": "value"}

        with pytest.raises(ValidationError) as exc_info:
            validator.validate(data)

        assert "Required field 'sic_code' is missing" in str(exc_info.value)

    def test_validate_with_sanitizer(self):
        """Test validation with sanitization."""
        validator = DataValidator()
        validator.add_rule(
            "sic_code",
            is_valid_sic_code,
            "Invalid SIC",
            sanitizer=lambda x: str(x).strip().zfill(4),
        )

        data = {"sic_code": "123"}  # Will be padded to "0123"
        result = validator.validate(data)

        assert result["sic_code"] == "0123"

    def test_validate_list(self):
        """Test validating a list of data."""
        validator = DataValidator()
        validator.add_rule("sic_code", is_valid_sic_code, "Invalid SIC")

        data_list = [
            {"sic_code": "2834"},  # Valid
            {"sic_code": "invalid"},  # Invalid
            {"sic_code": "7372"},  # Valid
        ]

        result = validator.validate_list(data_list)

        assert len(result) == 2  # Only valid records
        assert result[0]["sic_code"] == "2834"
        assert result[1]["sic_code"] == "7372"


class TestPreConfiguredValidators:
    """Test pre-configured validator factories."""

    def test_create_sic_validator(self):
        """Test SIC validator creation."""
        validator = create_sic_validator()

        # Test valid SIC data
        valid_data = {
            "sic_code": "2834",
            "sic_description": "Pharmaceutical Preparations",
        }
        result = validator.validate(valid_data)
        assert result["sic_code"] == "2834"
        assert "Pharmaceutical Preparations" in result["sic_description"]

        # Test invalid SIC code
        invalid_data = {"sic_code": "invalid"}
        with pytest.raises(ValidationError):
            validator.validate(invalid_data)

    def test_create_company_validator(self):
        """Test company validator creation."""
        validator = create_company_validator()

        # Test valid company data
        valid_data = {
            "cik": "123456",
            "company_name": "Apple Inc.",
            "ticker": "AAPL",
            "sic_code": "3571",
        }
        result = validator.validate(valid_data)
        assert result["cik"] == "0000123456"  # Should be zero-padded
        assert result["company_name"] == "Apple Inc."
        assert result["ticker"] == "AAPL"
        assert result["sic_code"] == "3571"

        # Test invalid company data
        invalid_data = {"cik": "invalid", "company_name": "Apple Inc."}
        with pytest.raises(ValidationError):
            validator.validate(invalid_data)


class TestValidationError:
    """Test ValidationError exception."""

    def test_validation_error_creation(self):
        """Test creating ValidationError with field and value."""
        error = ValidationError("Test error", field="test_field", value="test_value")

        assert str(error) == "Test error"
        assert error.field == "test_field"
        assert error.value == "test_value"

    def test_validation_error_without_details(self):
        """Test creating ValidationError without field and value."""
        error = ValidationError("Test error")

        assert str(error) == "Test error"
        assert error.field is None
        assert error.value is None


if __name__ == "__main__":
    pytest.main([__file__])
