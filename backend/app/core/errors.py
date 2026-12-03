"""One error format for the whole API: {"detail": "Readable message"}.

HTTPException already uses this shape. These two handlers make the other errors
use it too: invalid input (422) and unexpected crashes (500).
"""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Turn FastAPI's list of validation errors into one readable message (422).

    We report the first problem, for example "title: Field required".
    """
    first_error = exc.errors()[0]
    if first_error["type"] == "json_invalid":
        return JSONResponse(status_code=422, content={"detail": "Request body must be valid JSON."})

    # loc is where the bad value is, e.g. ("body", "title") or ("query", "limit").
    # The first part only says body/query/path, so we keep the field names after it.
    field = ".".join(str(part) for part in first_error["loc"][1:])
    message = first_error["msg"]
    detail = f"{field}: {message}" if field else message
    return JSONResponse(status_code=422, content={"detail": detail})


async def server_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Answer an unexpected crash with our format (500), without showing any internal details.

    The full error still appears in the backend's console for us to debug.
    """
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})
