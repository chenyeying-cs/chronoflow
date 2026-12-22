"""FastAPI 依赖注入：数据库会话、当前登录用户。"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False, description="登录后获得的 JWT")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """解析 Authorization: Bearer <token>，返回当前用户。"""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("请先登录")
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise UnauthorizedError("登录状态已失效，请重新登录")
    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("用户不存在或已被删除")
    return user
