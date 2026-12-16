from fastapi import HTTPException, status


class DistributedMemoryGridException(Exception):
    """Base exception for the application."""

    def __init__(
        self,
        message: str = "An application error occurred"
    ):
        self.message = message
        super().__init__(self.message)


class WorkerNotFoundException(DistributedMemoryGridException):
    """Raised when a worker cannot be found."""

    def __init__(self, worker_id: str):
        super().__init__(f"Worker '{worker_id}' was not found.")


class ModelNotFoundException(DistributedMemoryGridException):
    """Raised when a requested model is unavailable."""

    def __init__(self, model_id: str):
        super().__init__(f"Model '{model_id}' was not found.")


class ModelLoadingException(DistributedMemoryGridException):
    """Raised when model loading fails."""


class InferenceException(DistributedMemoryGridException):
    """Raised when inference execution fails."""


class ClusterException(DistributedMemoryGridException):
    """Raised when a cluster operation fails."""


class AuthenticationException(HTTPException):
    """Raised when authentication fails."""

    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class AuthorizationException(HTTPException):
    """Raised when a user lacks permission."""

    def __init__(self, detail: str = "Permission denied"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


class ResourceUnavailableException(HTTPException):
    """Raised when a required resource is unavailable."""

    def __init__(self, detail: str = "Resource unavailable"):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail
        )