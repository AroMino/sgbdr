"""Package des exceptions personnalisées"""

from .exceptions import (
    QueryError,
    DatabaseNotFoundError,
    TableNotFoundError,
    ColumnNotFoundError,
    ConstraintViolationError,
    PermissionDeniedError,
    TypeMismatchError,
    AuthenticationError,
    RoleNotFoundError,
    AlterError
)

__all__ = [
    'QueryError',
    'DatabaseNotFoundError',
    'TableNotFoundError',
    'ColumnNotFoundError',
    'ConstraintViolationError',
    'PermissionDeniedError',
    'TypeMismatchError',
    'AuthenticationError',
    'RoleNotFoundError',
    'AlterError'
]