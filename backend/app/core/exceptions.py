"""统一响应结构与异常处理。

所有接口返回 {"code": int, "message": str, "data": any}。
code 为 0 表示成功，非 0 与 HTTP 状态码保持一致，前端只需判断 code。
"""

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """业务异常基类，路由中直接 raise ApiError("任务不存在") 即可。"""

    def __init__(
        self,
        message: str,
        code: int = status.HTTP_400_BAD_REQUEST,
        status_code: int | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code or code
        super().__init__(message)


class NotFoundError(ApiError):
    def __init__(self, message: str = "资源不存在") -> None:
        super().__init__(message, code=status.HTTP_404_NOT_FOUND)


class UnauthorizedError(ApiError):
    def __init__(self, message: str = "未登录或登录已过期") -> None:
        super().__init__(message, code=status.HTTP_401_UNAUTHORIZED)


class ForbiddenError(ApiError):
    def __init__(self, message: str = "无权访问该资源") -> None:
        super().__init__(message, code=status.HTTP_403_FORBIDDEN)


def success(data: Any = None, message: str = "success") -> dict[str, Any]:
    return {"code": 0, "message": message, "data": data}


def error_body(code: int, message: str) -> dict[str, Any]:
    return {"code": code, "message": message, "data": None}


def _friendly_validation_message(exc: RequestValidationError) -> str:
    """把 pydantic 的报错压成一句人话，避免前端收到一堆英文结构。"""
    fields = []
    for item in exc.errors():
        loc = [str(part) for part in item.get("loc", []) if part not in ("body", "query", "path")]
        field = ".".join(loc) or "请求参数"
        fields.append(f"{field}: {item.get('msg', '格式不正确')}")
    return "参数校验失败 —— " + "；".join(fields[:3])


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.code, exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=error_body(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                _friendly_validation_message(exc),
            ),
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
        print(f"[ERROR] 未捕获异常：{exc!r}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_body(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                "服务器开小差了，请稍后重试",
            ),
        )
