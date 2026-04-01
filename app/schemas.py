from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    login: EmailStr
    password: str
    project_id: UUID
    env: str = Field(..., pattern="^(prod|preriod|stage)$")
    domain: str = Field(..., pattern="^(canary|regular)$")

class UserResponse(BaseModel):
    id: UUID
    created_at: datetime
    login: EmailStr
    project_id: UUID
    env: str
    domain: str
    locktime: Optional[datetime] = None

    class Config:
        from_attributes = True

class UserLockedResponse(UserResponse):
    pass