"""用户认证：注册、登录、获取当前用户。"""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ApiError, UnauthorizedError, success
from app.core.security import create_access_token, hash_password, verify_password
from app.models.category import Category
from app.models.user import User
from app.schemas.user import TokenOut, UserLogin, UserOut, UserRegister
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["认证"])

# 注册时自动创建的内置分类
DEFAULT_CATEGORIES = [
    ("工作", "#00CCFF", 1),
    ("学习", "#F79BCF", 2),
    ("考试", "#9B6BD6", 3),
    ("个人", "#67C23A", 4),
    ("其他", "#ECCE38", 5),
]


@router.post("/register", summary="用户注册", status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists:
        raise ApiError("该用户名已被注册")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        nickname=payload.nickname or payload.username,
    )
    try:
        db.add(user)
        db.flush()  # 拿到自增 ID，用于创建分类

        for name, color, order in DEFAULT_CATEGORIES:
            db.add(
                Category(
                    user_id=user.id,
                    name=name,
                    color=color,
                    is_default=1,
                    sort_order=order,
                )
            )
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise ApiError("用户名已存在，请更换后重试")
    except SQLAlchemyError as exc:
        db.rollback()
        raise ApiError(f"注册失败：{exc.__class__.__name__}", code=500)

    token = create_access_token(user.id)
    return success(
        TokenOut(access_token=token, user=UserOut.model_validate(user)).model_dump(mode="json"),
        message="注册成功",
    )


@router.post("/login", summary="用户登录")
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        # 统一提示，避免暴露用户名是否存在
        raise UnauthorizedError("用户名或密码错误")

    token = create_access_token(user.id)
    return success(
        TokenOut(access_token=token, user=UserOut.model_validate(user)).model_dump(mode="json"),
        message="登录成功",
    )


@router.get("/me", summary="获取当前登录用户")
def read_me(current_user: User = Depends(get_current_user)):
    return success(UserOut.model_validate(current_user).model_dump(mode="json"))
