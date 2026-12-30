"""Envelope estándar de errores y manejadores globales FastAPI (08-api-specification.md)."""

from typing import Any
from uuid import uuid4
import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("gym.errors")


class AppError(Exception):
    """Excepción de dominio/aplicación con código semántico y HTTP explícito."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 422,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


def get_request_id(request: Request) -> str:
    req_id = getattr(request.state, "request_id", None)
    if not req_id:
        req_id = f"req_{uuid4().hex[:12]}"
        request.state.request_id = req_id
    return req_id


def error_response(
    request: Request,
    code: str,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "request_id": get_request_id(request),
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(request, exc.code, exc.message, exc.status_code, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        cleaned = [
            {
                "loc": list(err.get("loc", ())),
                "msg": err.get("msg", "Valor inválido"),
                "type": err.get("type", "validation_error"),
            }
            for err in exc.errors()
        ]
        return error_response(
            request,
            code="VALIDATION_ERROR",
            message="Los datos enviados no cumplen el formato requerido.",
            status_code=422,
            details={"errors": cleaned},
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "UNPROCESSABLE_ENTITY",
            429: "TOO_MANY_REQUESTS",
        }
        return error_response(
            request,
            code=code_map.get(exc.status_code, "HTTP_ERROR"),
            message=str(exc.detail),
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = get_request_id(request)
        logger.exception("Unhandled exception [%s] on %s %s", req_id, request.method, request.url)
        return error_response(
            request,
            code="INTERNAL_SERVER_ERROR",
            message="Ocurrió un error interno inesperado. Intente nuevamente.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
