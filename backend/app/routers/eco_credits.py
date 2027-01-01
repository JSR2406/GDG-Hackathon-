from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app import crud, schemas, models
from app.database import get_db
from app.auth import current_actor, require_actor

router = APIRouter(prefix="/eco-credits", tags=["eco-credits"])

@router.get("/{user_id}", response_model=list[schemas.EcoCreditOut])
def get_user_eco_credits(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    if not crud.get_user(db, user_id):
        raise HTTPException(404, "Demo participant not found")
    return db.query(models.EcoCredit).filter_by(user_id=user_id).all()

@router.get("/leaderboard/top")
def get_leaderboard(limit: int = Query(10, ge=1, le=100), actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    points = func.sum(models.EcoCredit.amount).label("points")
    rows = db.query(models.User.id, models.User.name, points).join(models.EcoCredit).group_by(
        models.User.id, models.User.name
    ).order_by(points.desc(), models.User.id).limit(limit).all()
    return [{"rank": i + 1, "user_id": row.id, "user_name": row.name,
             "total_eco_credits": row.points, "demo_only": True} for i, row in enumerate(rows)]
