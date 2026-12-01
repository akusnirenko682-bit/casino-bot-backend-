from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import User, Transaction
from schemas import UserCreate, UserResponse

router = APIRouter()

@router.post("/register", response_model=UserResponse)
async def register_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == user_data.telegram_id))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        return existing_user
    
    new_user = User(
        telegram_id=user_data.telegram_id,
        username=user_data.username,
        balance=100
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    transaction = Transaction(
        user_id=new_user.id,
        type="bonus",
        amount=100,
        balance_after=100,
        meta={"reason": "registration_bonus"}
    )
    db.add(transaction)
    await db.commit()
    
    return new_user

@router.get("/{telegram_id}", response_model=UserResponse)
async def get_user(telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user

@router.get("/{telegram_id}/balance")
async def get_balance(telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"balance": user.balance}
