from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app import models
from app import crud, schemas
from app.auth import current_actor, issue_demo_token, require_actor
from app.database import get_db

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/demo-session", response_model=schemas.DemoSessionOut)
def create_demo_session(consent: schemas.DemoSessionCreate, db: Session = Depends(get_db)):
    # No personal details collected or real account created.
    db.execute(text("BEGIN IMMEDIATE"))
    if db.query(models.User).count() >= 500:
        db.rollback()
        raise HTTPException(429, "Synthetic participant capacity reached")
    code = uuid4().hex
    user = crud.create_user(db, schemas.UserCreate(
        name=f"Demo participant {code[:6]}", email=f"demo-{code}@example.invalid",
        semester=1, department="Synthetic campus", hostel="Synthetic campus"
    ))
    return {"id": user.id, "name": user.name, "access_token": issue_demo_token(user.id)}

@router.post("/")
def real_account_disabled():
    raise HTTPException(410, "Real account registration is disabled. Create a synthetic demo session.")

@router.get("/me", response_model=schemas.DemoParticipant)
def me(actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    user = crud.get_user(db, actor)
    if not user:
        raise HTTPException(401, "Demo session expired")
    return user

@router.get("/{user_id}", response_model=schemas.DemoParticipant)
def get_user(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    return me(actor, db)

@router.get("/{user_id}/stats", response_model=schemas.UserStatsOut)
def get_user_stats(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    stats = crud.get_user_stats(db, user_id)
    if not stats:
        raise HTTPException(404, "Demo participant not found")
    return stats
