"""One error format for the whole API: {"detail": "Readable message"}."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Turn FastAPI's list of validation errors into our single-message format.

    FastAPI normally answers 422 with a list of error objects. We report the
    first problem as one readable string, so every error in Sila has the same
    shape: {"detail": "..."}. HTTPException already uses this shape.
    """
    first_error = exc.errors()[0]
    # loc is the path to the bad value, e.g. ("body", "title"); keep the field names.
    field = ".".join(str(part) for part in first_error["loc"] if part != "body")
    message = first_error["msg"]
    detail = f"{field}: {message}" if field else message
    return JSONResponse(status_code=422, content={"detail": detail})
