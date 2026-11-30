from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import get_db
from app.database.models import User
from app.schemas.auth import (
    UserRegisterRequest, UserLoginRequest, RefreshTokenRequest,
    TokenResponse, UserResponse
)
from app.schemas.common import BaseResponse
from app.modules.auth.service import AuthService
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post(
    "/register",
    response_model=BaseResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user and organization admin"
)
async def register(
    req: UserRegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    user_resp = await AuthService.register_user(db, req)
    return BaseResponse(
        success=True,
        message="User registered successfully",
        data=user_resp
    )

@router.post(
    "/login",
    response_model=BaseResponse[TokenResponse],
    summary="Authenticate user and receive JWT tokens"
)
async def login(
    req: UserLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    token_resp = await AuthService.authenticate_user(db, req)
    return BaseResponse(
        success=True,
        message="Login successful",
        data=token_resp
    )

@router.post(
    "/refresh",
    response_model=BaseResponse[TokenResponse],
    summary="Refresh an expired access token"
)
async def refresh_token(
    req: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    token_resp = await AuthService.refresh_access_token(db, req.refresh_token)
    return BaseResponse(
        success=True,
        message="Token refreshed successfully",
        data=token_resp
    )

@router.get(
    "/me",
    response_model=BaseResponse[UserResponse],
    summary="Get current authenticated user profile"
)
async def get_me(
    current_user: User = Depends(get_current_user)
):
    user_resp = UserResponse(
        id=current_user.id,
        organization_id=current_user.organization_id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        roles=[r.id for r in current_user.roles]
    )
    return BaseResponse(
        success=True,
        message="Profile retrieved",
        data=user_resp
    )
