"""
Custom exceptions for the infrastructure hiring scanner.
Provides specific exception types for better error handling and debugging.
"""


class InfraScannerError(Exception):
    """Base exception for all infrastructure scanner errors."""
    pass


class ConfigurationError(InfraScannerError):
    """Raised when there's an issue with configuration."""
    pass


class AuthenticationError(InfraScannerError):
    """Raised when authentication fails."""
    pass


class ScrapingError(InfraScannerError):
    """Base exception for scraping-related errors."""
    pass


class NetworkError(ScrapingError):
    """Raised when network requests fail."""
    pass


class ParsingError(ScrapingError):
    """Raised when HTML parsing fails."""
    pass


class RateLimitError(ScrapingError):
    """Raised when rate limits are exceeded."""
    pass


class ValidationError(InfraScannerError):
    """Raised when data validation fails."""
    pass


class SheetsError(InfraScannerError):
    """Base exception for Google Sheets operations."""
    pass


class SheetsAuthenticationError(SheetsError):
    """Raised when Google Sheets authentication fails."""
    pass


class SheetsWriteError(SheetsError):
    """Raised when writing to Google Sheets fails."""
    pass


class EmailError(InfraScannerError):
    """Base exception for email operations."""
    pass


class EmailConfigurationError(EmailError):
    """Raised when email configuration is invalid."""
    pass


class EmailSendError(EmailError):
    """Raised when sending email fails."""
    pass


class DataProcessingError(InfraScannerError):
    """Raised when data processing fails."""
    pass


class JobValidationError(ValidationError):
    """Raised when job data validation fails."""
    pass


class CompanyExtractionError(ScrapingError):
    """Raised when company name extraction fails."""
    pass


class URLValidationError(ValidationError):
    """Raised when URL validation fails."""
    pass


class LocationValidationError(ValidationError):
    """Raised when location validation fails."""
    pass


class RoleTypeError(ValidationError):
    """Raised when role type determination fails."""
    pass 