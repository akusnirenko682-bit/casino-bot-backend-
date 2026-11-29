from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    telegram_id: int
    username: Optional[str] = None

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    balance: int
    total_deposited_stars: int
    total_withdrawn_stars: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class TaskResponse(BaseModel):
    id: int
    name: str
    type: str
    reward: int
    target: Optional[str] = None
    
    class Config:
        from_attributes = True

class BetRequest(BaseModel):
    game_type: str
    bet_amount: int
    # Для Dice
    target_number: Optional[int] = None  # 1-100
    # Для Crash
    auto_cashout: Optional[float] = None
    # Для Mines
    mines_count: Optional[int] = None

class BetResponse(BaseModel):
    bet_id: int
    game_type: str
    bet_amount: int
    multiplier: float
    win_amount: int
    profit: int
    is_win: bool
    result: Optional[dict] = None

class WithdrawalRequest(BaseModel):
    stars_amount: int

class WithdrawalResponse(BaseModel):
    id: int
    stars_amount: int
    coins_amount: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True
