from backend.app.errors.service.app_error import AppError


class NetworkManagerNotFoundError(AppError):
    status_code = 404
    code = "network_manager_not_found"

    def __init__(self) -> None:
        super().__init__("המשתמש שנבחר אינו מנהל פעיל.")
