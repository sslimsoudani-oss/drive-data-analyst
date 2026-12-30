class AnalystError(Exception):
    """Base error for expected analyst failures."""


class UnauthorizedAccessError(AnalystError):
    """Raised when a caller attempts an operation outside the read-only contract."""


class SourceError(AnalystError):
    """Raised for an invalid or unsupported data source."""


class DatasetError(AnalystError):
    """Raised for invalid CSV input."""


class DatasetLimitError(DatasetError):
    """Raised when a dataset exceeds the configured limits."""


class InvalidColumnError(DatasetError):
    """Raised when a requested column does not exist."""


class InvalidFilterError(DatasetError):
    """Raised when a filter cannot be evaluated deterministically."""


class InvalidNumericValueError(DatasetError):
    """Raised when an aggregate encounters a non-numeric value."""


class StaleResultError(AnalystError):
    """Raised when stored data no longer matches its recorded hash."""


class UnsupportedQuestionError(AnalystError):
    """Raised when the deterministic question parser does not support a request."""


class SessionNotFoundError(AnalystError):
    """Raised when a requested local session does not exist."""
