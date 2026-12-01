from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.services.errors import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    ServiceError,
    TaskNotFound,
    TaskOwnerForbidden,
    UserNotFound,
)

SERVICE_ERRORS: dict[type[ServiceError], tuple[int, str]] = {
    EmailAlreadyRegistered: (status.HTTP_409_CONFLICT, "Email уже зарегистрирован"),
    InvalidCredentials: (status.HTTP_401_UNAUTHORIZED, "Неверный email или пароль"),
    TaskNotFound: (status.HTTP_404_NOT_FOUND, "Задача не найдена"),
    TaskOwnerForbidden: (status.HTTP_403_FORBIDDEN, "Нельзя назначить задачу другому пользователю"),
    UserNotFound: (status.HTTP_404_NOT_FOUND, "Пользователь не найден"),
}


async def handle_service_error(request: Request, error: ServiceError) -> JSONResponse:
    status_code, detail = SERVICE_ERRORS[type(error)]
    return JSONResponse({"detail": detail}, status_code=status_code)


async def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # Стандартный ответ FastAPI повторяет присланные данные, включая пароль
    details = [
        {"type": item["type"], "loc": item["loc"], "msg": item["msg"]} for item in error.errors()
    ]
    return JSONResponse({"detail": details}, status_code=422)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ServiceError, handle_service_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
