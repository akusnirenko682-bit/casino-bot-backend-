from sqlalchemy import Column, Integer, BigInteger, String, Boolean, DateTime, ForeignKey, JSON, DECIMAL
from sqlalchemy.sql import func
from database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255))
    balance = Column(BigInteger, default=100)
    total_deposited_stars = Column(BigInteger, default=0)
    total_withdrawn_stars = Column(BigInteger, default=0)
    created_at = Column(DateTime, server_default=func.now())
    last_daily_bonus = Column(DateTime)

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # subscribe, join_bot, invite, etc.
    reward = Column(BigInteger, nullable=False)
    target = Column(String(255))  # @channel or @bot
    is_active = Column(Boolean, default=True)

class UserTask(Base):
    __tablename__ = "user_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    completed_at = Column(DateTime, server_default=func.now())

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String(50), nullable=False)  # deposit, withdraw, bet, win, bonus, task
    amount = Column(BigInteger, nullable=False)
    balance_after = Column(BigInteger, nullable=False)
    metadata = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())

class GameRound(Base):
    __tablename__ = "game_rounds"
    
    id = Column(Integer, primary_key=True, index=True)
    game_type = Column(String(50), nullable=False)  # dice, crash, mines
    server_seed_hash = Column(String(64), nullable=False)
    result = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())

class Bet(Base):
    __tablename__ = "bets"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    round_id = Column(Integer, ForeignKey("game_rounds.id"), nullable=False)
    game_type = Column(String(50), nullable=False)
    bet_amount = Column(BigInteger, nullable=False)
    multiplier = Column(DECIMAL(10, 4))
    win_amount = Column(BigInteger, default=0)
    profit = Column(BigInteger, default=0)
    is_win = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())

class Withdrawal(Base):
    __tablename__ = "withdrawals"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    stars_amount = Column(BigInteger, nullable=False)
    coins_amount = Column(BigInteger, nullable=False)
    status = Column(String(50), default="pending")  # pending, completed, rejected
    created_at = Column(DateTime, server_default=func.now())
