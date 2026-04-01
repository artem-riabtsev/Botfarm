from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import engine
from app.models import Base
from app.routers import users

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: создаем таблицы
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown: закрываем соединения
    await engine.dispose()

app = FastAPI(
    title="Botfarm Service",
    description="Сервис для управления пользователями-ботами для E2E-тестирования",
    version="1.0.0",
    lifespan=lifespan
)

# Подключаем роутеры
app.include_router(users.router)

@app.get("/")
async def root():
    return {"message": "Botfarm service is running"}

@app.get("/health")
async def health():
    return {"status": "ok"}