import uuid
from fastapi import HTTPException, status

def parse_uuid(value: str | uuid.UUID) -> uuid.UUID:
    """
    Parses a string into a UUID.
    Raises an HTTP 400 Exception if the format is invalid.
    """
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(value)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid UUID format.")
