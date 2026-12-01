from backend.app.errors.service.app_error import AppError


class InvalidSignerError(AppError):
    status_code = 422
    code = "invalid_signer"

    def __init__(self) -> None:
        super().__init__("החותם שנבחר אינו מנהל פעיל במוסד.")
