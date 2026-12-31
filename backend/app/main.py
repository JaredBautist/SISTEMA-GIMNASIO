"""Punto de entrada ASGI FastAPI: middlewares de observabilidad, CORS, healthcheck y routers /api/v1."""

import json
import logging
import time
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.db.session import get_db
from app.modules.attendance.router import router as attendance_router
from app.modules.auth.router import router as auth_router
from app.modules.customers.router import router as customers_router
from app.modules.finance.router import closings_router, finance_router
from app.modules.memberships.router import memberships_router, plans_router
from app.modules.payment_references.router import router as payment_references_router
from app.modules.payments.router import payments_router, receipts_router
from app.modules.reports.router import dashboard_router, reports_router
from app.modules.routines.router import (
    customer_routines_router,
    exercises_router,
    routines_router,
)
from app.modules.settings.router import router as settings_router
from app.modules.users.router import router as users_router

logging.basicConfig(level=logging.INFO, format="%(message)s")
access_logger = logging.getLogger("gym.access")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="API REST modular para gestión y administración de gimnasios.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def structured_logging_middleware(request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-ID") or f"req_{uuid4().hex[:12]}"
        request.state.request_id = req_id
        start = time.perf_counter()
        response: Response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = req_id
        access_logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": req_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        return response

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    def healthcheck(db: Session = Depends(get_db)) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}

    prefix = settings.api_v1_prefix
    app.include_router(auth_router, prefix=prefix)
    app.include_router(users_router, prefix=prefix)
    app.include_router(settings_router, prefix=prefix)
    app.include_router(customers_router, prefix=prefix)
    app.include_router(plans_router, prefix=prefix)
    app.include_router(memberships_router, prefix=prefix)
    app.include_router(attendance_router, prefix=prefix)
    app.include_router(payment_references_router, prefix=prefix)
    app.include_router(payments_router, prefix=prefix)
    app.include_router(receipts_router, prefix=prefix)
    app.include_router(exercises_router, prefix=prefix)
    app.include_router(routines_router, prefix=prefix)
    app.include_router(customer_routines_router, prefix=prefix)
    app.include_router(finance_router, prefix=prefix)
    app.include_router(closings_router, prefix=prefix)
    app.include_router(dashboard_router, prefix=prefix)
    app.include_router(reports_router, prefix=prefix)

    return app


app = create_app()
