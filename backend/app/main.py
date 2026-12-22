"""FastAPI 应用入口。

启动：python run.py  或  uvicorn app.main:app --reload
文档：http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import agent, auth, categories, tasks
from app.core.config import settings
from app.core.database import check_connection
from app.core.exceptions import register_exception_handlers, success


@asynccontextmanager
async def lifespan(app: FastAPI):
    if check_connection():
        print(f"[OK] 数据库已连接：{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    else:
        print("[WARN] 数据库未连接，请检查 .env 中的 DB_* 配置")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="管理信息系统实践周作业 · 智能日程管理系统后端",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

api_router = APIRouter(prefix=settings.API_PREFIX)

api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(tasks.router)
api_router.include_router(agent.router)


@api_router.get("/health", tags=["系统"], summary="健康检查")
def health():
    return success({"status": "ok", "db": check_connection(), "version": settings.APP_VERSION})


app.include_router(api_router)


@app.get("/", include_in_schema=False)
def index():
    return {"code": 0, "message": "智能日程管理系统 API 运行中", "data": {"docs": "/docs"}}
