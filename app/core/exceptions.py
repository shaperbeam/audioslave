from typing import Any, Dict, Optional
from fastapi import HTTPException, status

class GigGuardException(HTTPException):
    def __init__(
        self,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        detail: str = "A business logic error occurred",
        headers: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(status_code=status_code, detail=detail, headers=headers)

class AuthenticationError(GigGuardException):
    def __init__(self, detail: str = "Could not validate credentials"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )

class PermissionDeniedError(GigGuardException):
    def __init__(self, detail: str = "Insufficient permissions for this operation"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

class NotFoundError(GigGuardException):
    def __init__(self, entity: str = "Resource", entity_id: Any = ""):
        detail = f"{entity} with identifier '{entity_id}' was not found" if entity_id else f"{entity} not found"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

class TenantViolationError(GigGuardException):
    def __init__(self, detail: str = "Cross-tenant access prohibited"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

class DuplicateResourceError(GigGuardException):
    def __init__(self, detail: str = "Resource already exists"):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)

class ValidationError(GigGuardException):
    def __init__(self, detail: str = "Validation failed"):
        code = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)
        super().__init__(status_code=code, detail=detail)
