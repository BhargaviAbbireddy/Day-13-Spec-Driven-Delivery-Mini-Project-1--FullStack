from fastapi import Request
from fastapi.responses import JSONResponse


class AppProblemError(Exception):
    """Domain or HTTP error rendered as RFC 9457 Problem Details."""

    def __init__(
        self,
        status_code: int,
        title: str,
        detail: str,
        error_type: str = "about:blank",
    ) -> None:
        self.status_code = status_code
        self.title = title
        self.detail = detail
        self.error_type = error_type
        super().__init__(detail)


def problem_response(
    status_code: int,
    title: str,
    detail: str,
    instance: str,
    error_type: str = "about:blank",
    errors: list[dict] | None = None,
) -> JSONResponse:
    payload: dict = {
        "type": error_type,
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": instance,
    }
    if errors is not None:
        payload["errors"] = errors
    return JSONResponse(
        status_code=status_code,
        content=payload,
        media_type="application/problem+json",
    )


async def app_problem_handler(request: Request, exc: AppProblemError) -> JSONResponse:
    return problem_response(
        status_code=exc.status_code,
        title=exc.title,
        detail=exc.detail,
        instance=str(request.url.path),
        error_type=exc.error_type,
    )
