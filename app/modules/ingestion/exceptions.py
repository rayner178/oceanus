class IngestionError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class IngestionNotFoundError(IngestionError):
    pass


class IngestionFileError(IngestionError):
    pass


class IngestionValidationError(IngestionError):
    def __init__(self, message: str, errors: list[dict], job_id: str | None = None) -> None:
        super().__init__(message)
        self.errors = errors
        self.job_id = job_id
