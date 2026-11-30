import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from database import engine, Base, async_session
from models import Task
from routers import users, tasks, games


# Данные для инициализации заданий
TASKS_DATA = [
    {
        "name": "Подписаться на основной канал",
        "type": "subscribe",
        "reward": 100,
        "target": "@[ЗАМЕНИ_НА_СВОЙ_ОСНОВНОЙ_КАНАЛ]"
    },
    {
        "name": "Подписаться на канал-партнер 1",
        "type": "subscribe",
        "reward": 50,
        "target": "@[ЗАМЕНИ_НА_ПАРТНЕР_1]"
    },
    {
        "name": "Подписаться на канал-партнер 2",
        "type": "subscribe",
        "reward": 50,
        "target": "@[ЗАМЕНИ_НА_ПАРТНЕР_2]"
    },
    {
        "name": "Зайти в бот-партнер 1 (Farming Simulator)",
        "type": "join_bot",
        "reward": 100,
        "target": "@[ЗАМЕНИ_НА_FARMING_BOT]"
    },
    {
        "name": "Зайти в бот-партнер 2 (Номерной знак)",
        "type": "join_bot",
        "reward": 100,
        "target": "@[ЗАМЕНИ_НА_PLATE_BOT]"
    },
    {
        "name": "Пригласить 1 друга",
        "type": "invite",
        "reward": 100,
        "target": "1"
    },
    {
        "name": "Пригласить 3 друзей",
        "type": "invite",
        "reward": 150,
        "target": "3"
    },
    {
        "name": "Сделать первую ставку",
        "type": "first_bet",
        "reward": 100,
        "target": None
    },
    {
        "name": "Пополнить баланс на 10+ звезд",
        "type": "deposit",
        "reward": 150,
        "target": "10"
    },
    {
        "name": "Зайти в бота 3 дня подряд",
        "type": "daily",
        "reward": 100,
        "target": "3"
    }
]


async def init_db_and_tasks():
    """Создает таблицы и заполняет задания при первом запуске"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with async_session() as session:
        result = await session.execute(select(Task))
        if not result.scalars().all():
            for task_data in TASKS_DATA:
                session.add(Task(**task_data))
            await session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle события приложения (замена устаревшему on_event)"""
    print("🚀 Инициализация базы данных и заданий...")
    await init_db_and_tasks()
    print("✅ База данных готова!")
    yield
    # Здесь можно добавить логику закрытия, если понадобится


app = FastAPI(
    title="Casino Bot API",
    description="Backend для казино-бота в Telegram",
    version="1.0.0",
    lifespan=lifespan
)

# Разрешаем CORS для Mini App
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ В продакшене замени "*" на реальный домен Mini App
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(games.router, prefix="/api/games", tags=["games"])


@app.get("/")
async def root():
    return {
        "message": "Casino Bot API is running 🎰",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Эндпоинт для проверки работоспособности (нужен для Render)"""
    return {"status": "healthy"}
