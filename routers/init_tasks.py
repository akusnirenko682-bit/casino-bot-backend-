import asyncio
from sqlalchemy import select
from database import async_session, init_db
from models import Task

async def init_tasks():
    await init_db()
    
    async with async_session() as session:
        # Проверяем, есть ли уже задания
        result = await session.execute(select(Task))
        existing_tasks = result.scalars().all()
        
        if existing_tasks:
            print("Задания уже инициализированы")
            return
        
        # Список заданий
        tasks_data = [
            {
                "name": "Подписаться на основной канал",
                "type": "subscribe",
                "reward": 100,
                "target": "@your_main_channel"
            },
            {
                "name": "Подписаться на канал-партнер 1",
                "type": "subscribe",
                "reward": 50,
                "target": "@partner_channel_1"
            },
            {
                "name": "Подписаться на канал-партнер 2",
                "type": "subscribe",
                "reward": 50,
                "target": "@partner_channel_2"
            },
            {
                "name": "Зайти в бот-партнер 1",
                "type": "join_bot",
                "reward": 100,
                "target": "@partner_bot_1"
            },
            {
                "name": "Зайти в бот-партнер 2",
                "type": "join_bot",
                "reward": 100,
                "target": "@partner_bot_2"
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
        
        # Создаем задания
        for task_data in tasks_data:
            task = Task(**task_data)
            session.add(task)
        
        await session.commit()
        print(f"Создано {len(tasks_data)} заданий")

if __name__ == "__main__":
    asyncio.run(init_tasks())
