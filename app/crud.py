from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timedelta

from app.models import User
from app.schemas import UserCreate
from app.services.security import hash_password
from app.config import settings

async def create_user(db: AsyncSession, user_data: UserCreate) -> User:
    hashed = hash_password(user_data.password)
    db_user = User(
        login=user_data.login,
        password=hashed,
        project_id=user_data.project_id,
        env=user_data.env,
        domain=user_data.domain,
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

async def get_users(db: AsyncSession) -> Sequence[User]:
    result = await db.execute(select(User))
    return result.scalars().all()

async def lock_user(db: AsyncSession) -> User | None:
    timeout_ago = datetime.utcnow() - timedelta(seconds=settings.LOCK_TIMEOUT_SECONDS)
    
    stmt = select(User).where(
        (User.locktime == None) | (User.locktime < timeout_ago)
    ).limit(1)
    
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        return None
    
    user.locktime = datetime.utcnow()
    await db.commit()
    await db.refresh(user)
    return user

async def free_all_users(db: AsyncSession) -> None:
    await db.execute(update(User).values(locktime=None))
    await db.commit()