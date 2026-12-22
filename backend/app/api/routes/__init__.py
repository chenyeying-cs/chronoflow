"""路由模块统一出口。"""

from app.api.routes import auth, categories, tasks

__all__ = ["auth", "categories", "tasks"]
