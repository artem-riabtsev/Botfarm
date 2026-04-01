from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app import crud
from app.schemas import UserCreate, UserResponse, UserLockedResponse
from app.database import get_db

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Создать нового пользователя в ботоферме.
    """
    # Проверяем, существует ли пользователь с таким логином
    existing_users = await crud.get_users(db)
    if any(u.login == user_data.login for u in existing_users):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this login already exists"
        )
    
    return await crud.create_user(db, user_data)


@router.get("/", response_model=List[UserResponse])
async def get_users(
    db: AsyncSession = Depends(get_db)
):
    """
    Получить список всех существующих пользователей.
    """
    return await crud.get_users(db)


@router.post("/lock", response_model=UserLockedResponse)
async def lock_user(
    db: AsyncSession = Depends(get_db)
):
    """
    Заблокировать первого доступного пользователя.
    Ищет первого незанятого пользователя, накладывает блокировку
    и возвращает его для использования в E2E-тестах.
    """
    user = await crud.lock_user(db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No available user found"
        )
    return user


@router.post("/free", status_code=status.HTTP_200_OK)
async def free_users(
    db: AsyncSession = Depends(get_db)
):
    """
    Снять блокировки со всех пользователей в системе.
    """
    await crud.free_all_users(db)
    return {"status": "ok", "message": "All users unlocked"}