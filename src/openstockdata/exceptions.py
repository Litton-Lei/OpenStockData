"""Package exceptions."""


class OpenStockDataError(Exception):
    """Base exception for OpenStockData."""


class DataSourceError(OpenStockDataError):
    """Raised when an upstream public data source returns invalid data."""


class OptionalDependencyError(OpenStockDataError):
    """Raised when an optional dependency is required for an endpoint."""


class ConfigurationError(OpenStockDataError):
    """Raised when an endpoint needs missing user configuration."""
