from common.events import record_event
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def refuse_invalid_request(request, error):
    route = request.scope.get("route")
    record_event("input_refused", route=getattr(route, "path", "unknown"))
    return JSONResponse({"detail": "invalid request"}, 422)


def create_app(name, lifespan=None):
    app = FastAPI(
        title=name,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_exception_handler(RequestValidationError, refuse_invalid_request)

    @app.get("/health")
    def health():
        return {"service": name, "status": "ok"}

    return app
