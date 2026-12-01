from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import User, GameRound, Bet, Transaction
from schemas import BetRequest, BetResponse
import hashlib
import secrets
import time

router = APIRouter()

HOUSE_EDGE = 0.03

def generate_server_seed():
    return secrets.token_hex(32)

def hash_seed(seed):
    return hashlib.sha256(seed.encode()).hexdigest()

def generate_dice_result(server_seed, client_seed, nonce):
    combined = f"{server_seed}:{client_seed}:{nonce}"
    hash_result = hashlib.sha256(combined.encode()).hexdigest()
    number = int(hash_result[:8], 16)
    result = (number % 10000) / 100 + 1
    return round(result, 2)


@router.post("/dice/bet", response_model=BetResponse)
async def play_dice(bet_data: BetRequest, telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if bet_data.bet_amount <= 0:
        raise HTTPException(status_code=400, detail="Invalid bet amount")
    
    if user.balance < bet_data.bet_amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    if not bet_data.target_number or bet_data.target_number < 1 or bet_data.target_number > 100:
        raise HTTPException(status_code=400, detail="Target number must be between 1 and 100")
    
    server_seed = generate_server_seed()
    server_seed_hash = hash_seed(server_seed)
    client_seed = str(int(time.time() * 1000))
    nonce = 1
    
    game_round = GameRound(
        game_type="dice",
        server_seed_hash=server_seed_hash,
        result=None
    )
    db.add(game_round)
    await db.flush()
    
    result_number = generate_dice_result(server_seed, client_seed, nonce)
    
    is_win = result_number > bet_data.target_number
    
    win_chance = (100 - bet_data.target_number) / 100
    
    if win_chance == 0:
        multiplier = 0
    else:
        multiplier = (1 / win_chance) * (1 - HOUSE_EDGE)
    
    if is_win:
        win_amount = int(bet_data.bet_amount * multiplier)
        profit = win_amount - bet_data.bet_amount
    else:
        win_amount = 0
        profit = -bet_data.bet_amount
    
    user.balance += profit
    
    bet = Bet(
        user_id=user.id,
        round_id=game_round.id,
        game_type="dice",
        bet_amount=bet_data.bet_amount,
        multiplier=multiplier,
        win_amount=win_amount,
        profit=profit,
        is_win=is_win
    )
    db.add(bet)
    
    game_round.result = {
        "result_number": result_number,
        "target_number": bet_data.target_number,
        "server_seed": server_seed,
        "client_seed": client_seed,
        "nonce": nonce
    }
    
    transaction = Transaction(
        user_id=user.id,
        type="bet" if profit < 0 else "win",
        amount=abs(profit),
        balance_after=user.balance,
        meta={
            "bet_id": bet.id,
            "game_type": "dice",
            "result_number": result_number,
            "target_number": bet_data.target_number
        }
    )
    db.add(transaction)
    
    await db.commit()
    await db.refresh(bet)
    
    return BetResponse(
        bet_id=bet.id,
        game_type="dice",
        bet_amount=bet.bet_amount,
        multiplier=float(bet.multiplier),
        win_amount=bet.win_amount,
        profit=bet.profit,
        is_win=bet.is_win,
        result={
            "result_number": result_number,
            "server_seed_hash": server_seed_hash,
            "server_seed": server_seed,
            "client_seed": client_seed,
            "nonce": nonce
        }
    )


@router.get("/dice/history/{telegram_id}")
async def get_dice_history(telegram_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    result = await db.execute(
        select(Bet)
        .where(Bet.user_id == user.id, Bet.game_type == "dice")
        .order_by(Bet.created_at.desc())
        .limit(20)
    )
    bets = result.scalars().all()
    
    return {
        "history": [
            {
                "bet_id": bet.id,
                "bet_amount": bet.bet_amount,
                "multiplier": float(bet.multiplier),
                "win_amount": bet.win_amount,
                "profit": bet.profit,
                "is_win": bet.is_win,
                "created_at": bet.created_at.isoformat()
            }
            for bet in bets
        ]
    }
