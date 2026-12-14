from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.rate_limit import RateLimitUnavailable
from app.api.routes.auth import router as auth_router
from app.api.routes.health import router as health_router
from app.api.routes.onboarding import router as onboarding_router
from app.api.routes.organizations import router as organizations_router
from app.api.routes.regions import router as regions_router
from app.api.routes.branches import router as branches_router
from app.api.routes.departments import router as departments_router
from app.api.routes.employees import router as employees_router
from app.api.routes.roles import router as roles_router
from app.api.routes.permissions import router as permissions_router
from app.api.routes.user_roles import router as user_roles_router
from app.api.routes.admin import router as admin_router
from app.api.routes.users import router as users_router
from app.api.routes.teams import router as teams_router
from app.api.routes.messaging import router as messaging_router
from app.api.routes.attachments import router as attachments_router
from app.api.routes.channels import router as channels_router
from app.api.routes.announcements import router as announcements_router
from app.api.routes.roadmap import router as roadmap_router
from app.api.routes.search import router as search_router
from app.api.routes.realtime import router as realtime_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.middleware import (
    request_logging_middleware,
    security_headers_middleware,
    private_messaging_middleware,
)

configure_logging()

app = FastAPI(title=f"{settings.app_name} API")


@app.exception_handler(RateLimitUnavailable)
async def rate_limit_unavailable_handler(request, exc):
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Authentication is temporarily unavailable. "
                "Please try again later."
            ),
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Link"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.allowed_host_list,
)

app.middleware("http")(request_logging_middleware)
app.middleware("http")(security_headers_middleware)
app.middleware("http")(private_messaging_middleware)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(onboarding_router)
app.include_router(organizations_router)
app.include_router(regions_router)
app.include_router(branches_router)
app.include_router(departments_router)
app.include_router(teams_router)
app.include_router(messaging_router)
app.include_router(attachments_router)
app.include_router(channels_router)
app.include_router(announcements_router)
app.include_router(employees_router)
app.include_router(roles_router)
app.include_router(permissions_router)
app.include_router(user_roles_router)
app.include_router(users_router)
app.include_router(admin_router)
app.include_router(roadmap_router)
app.include_router(search_router)
app.include_router(realtime_router)


FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    include_in_schema=False,
)
async def serve_frontend(full_path: str, request: Request):
    if full_path == "api" or full_path.startswith("api/"):
        return JSONResponse(
            status_code=404,
            content={"detail": "Not Found"},
        )

    if request.method not in {"GET", "HEAD"}:
        return JSONResponse(
            status_code=405,
            content={"detail": "Method Not Allowed"},
            headers={"Allow": "GET, HEAD"},
        )

    index_file = FRONTEND_DIST / "index.html"
    if not index_file.is_file():
        return JSONResponse(
            status_code=404,
            content={"detail": "Frontend build not found"},
        )

    requested_file = (FRONTEND_DIST / full_path).resolve()
    if (
        requested_file.is_relative_to(FRONTEND_DIST.resolve())
        and requested_file.is_file()
    ):
        return FileResponse(requested_file)

    return FileResponse(index_file)

