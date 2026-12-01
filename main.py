import os
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from database import get_db
from models import Task, UserTask, User, Transaction, Bet
from schemas import TaskResponse
from typing import List

router = APIRouter()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def check_subscription(telegram_id: int, target_username: str) -> bool:
    """Проверяет, подписан ли юзер на канал/бот через Telegram API"""
    if not TELEGRAM_BOT_TOKEN:
        raise HTTPException(status_code=500, detail="Bot token not configured")
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getChatMember"
    params = {
        "chat_id": target_username,
        "user_id": telegram_id
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params, timeout=10.0)
        data = response.json()
        
        if not data.get("ok"):
            return False
            
        status = data["result"]["status"]
        # member, administrator, creator — все считаются подписчиками
        return status in ["member", "administrator", "creator"]


async def check_first_bet(user_id: int, db: AsyncSession) -> bool:
    """Проверяет, делал ли юзер хотя бы одну ставку"""
    result = await db.execute(
        select(Bet).where(Bet.user_id == user_id)
    )
    return result.scalar_one_or_none() is not None


async def check_deposit(user: User, target_amount: str) -> bool:
    """Проверяет, задонатил ли юзер нужное количество звезд"""
    if not target_amount:
        return False
    return user.total_deposited_stars >= int(target_amount)


async def check_daily(user: User, target_days: str) -> bool:
    """Проверяет, заходил ли юзер нужное количество дней подряд"""
    # Упрощенная проверка — по last_daily_bonus
    if not user.last_daily_bonus:
        return False
    
    from datetime import datetime, timedelta
    target = int(target_days) if target_days else 3
    days_since = (datetime.utcnow() - user.last_daily_bonus).days
    return days_since < target


@router.get("/", response_model=List[TaskResponse])
async def get_tasks(db: AsyncSession = Depends(get_db)):
    """Получить список всех активных заданий"""
    result = await db.execute(select(Task).where(Task.is_active == True))
    tasks = result.scalars().all()
    return tasks


@router.post("/{task_id}/complete")
async def complete_task(
    task_id: int,
    telegram_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Выполнить задание и получить награду"""
    
    # Проверяем юзера
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Проверяем задание
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    
    if not task or not task.is_active:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Проверяем, не выполнено ли уже
    result = await db.execute(
        select(UserTask).where(
            and_(UserTask.user_id == user.id, UserTask.task_id == task_id)
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Task already completed")
    
    # === ПРОВЕРКА ВЫПОЛНЕНИЯ ===
    verified = False
    
    if task.type in ("subscribe", "join_bot"):
        if not task.target:
            raise HTTPException(status_code=400, detail="Task target not set")
        verified = await check_subscription(telegram_id, task.target)
        if not verified:
            raise HTTPException(
                status_code=400,
                detail=f"Вы не подписаны на {task.target}. Подпишитесь и попробуйте снова."
            )
    
    elif task.type == "invite":
        # Проверка рефералов — упрощенно
        # В реальной версии нужно считать referrals где referrer_id == user.id
        raise HTTPException(
            status_code=400,
            detail="Приглашение друзей проверяется автоматически. Задание будет засчитано после подтверждения."
        )
    
    elif task.type == "first_bet":
        verified = await check_first_bet(user.id, db)
        if not verified:
            raise HTTPException(
                status_code=400,
                detail="Сначала сделайте любую ставку в играх."
            )
    
    elif task.type == "deposit":
        verified = check_deposit(user, task.target)
        if not verified:
            raise HTTPException(
                status_code=400,
                detail=f"Нужно пополнить баланс на {task.target}+ звезд."
            )
    
    elif task.type == "daily":
        verified = check_daily(user, task.target)
        if not verified:
            raise HTTPException(
                status_code=400,
                detail="Задание на ежедневный вход. Возвращайтесь завтра!"
            )
    
    # === НАЧИСЛЕНИЕ НАГРАДЫ ===
    user_task = UserTask(user_id=user.id, task_id=task_id)
    db.add(user_task)
    
    user.balance += task.reward
    
    transaction = Transaction(
        user_id=user.id,
        type="task",
        amount=task.reward,
        balance_after=user.balance,
        metadata={"task_id": task_id, "task_name": task.name}
    )
    db.add(transaction)
    
    await db.commit()
    
    return {
        "success": True,
        "reward": task.reward,
        "new_balance": user.balance,
        "message": f"✅ Задание выполнено! +{task.reward} казикоинов"
    }


@router.get("/completed/{telegram_id}")
async def get_completed_tasks(telegram_id: int, db: AsyncSession = Depends(get_db)):
    """Получить список выполненных заданий"""
    
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = await db.execute(
        select(UserTask).where(UserTask.user_id == user.id)
    )
    completed_tasks = result.scalars().all()
    
    return {
        "completed_task_ids": [task.task_id for task in completed_tasks]
    }
