from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.dependencies import get_current_user
from app.core.database import get_db
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from app.services.auth_service import (
    register_user,
    login_user
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    user = await register_user(
        db=db,
        full_name=user_data.full_name,
        email=str(user_data.email),
        password=user_data.password
    )

    return user


@router.post(
    "/login",
    response_model=TokenResponse
)
async def login(
    user_data: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    result = await login_user(
        db=db,
        email=str(user_data.email),
        password=user_data.password
    )

    return result


@router.get(
    "/me",
    response_model=UserResponse
)
async def get_my_profile(
    current_user=Depends(get_current_user)
):
    return current_user