from backend.app.errors.service.app_error import AppError


class NetworkManagerSameInstitutionError(AppError):
    status_code = 409
    code = "network_manager_same_institution"

    def __init__(self) -> None:
        super().__init__("המנהל כבר שייך למוסד הזה, אין צורך להוסיף לו גישה.")
