from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from app import models
from app import crud, schemas
from app.auth import current_actor, require_actor
from app.database import get_db
from typing import Optional

router = APIRouter(prefix="/lost-found", tags=["lost-found"])

@router.post("/", response_model=schemas.LostFoundOut)
def create_lost_found_item(item: schemas.LostFoundCreate, user_id: int = Query(...), actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    db.execute(text("BEGIN IMMEDIATE"))
    if db.query(models.LostFound).filter_by(user_id=actor).count() >= 50:
        db.rollback()
        raise HTTPException(429, "Synthetic notice capacity reached")
    return crud.create_lost_found(db, item, actor)

@router.post("/upload")
def upload_disabled(actor: int = Depends(current_actor)):
    raise HTTPException(410, "Photo publication is disabled in the synthetic demo")

@router.get("/", response_model=list[schemas.LostFoundOut])
def get_lost_found_items(type: Optional[str] = Query(None), category: Optional[str] = Query(None), actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    if category:
        return crud.get_lost_found_by_category(db, category)
    return crud.get_lost_found_items(db, type_filter=type)

@router.get("/{item_id}", response_model=schemas.LostFoundOut)
def get_lost_found_item(item_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    item = db.query(crud.models.LostFound).filter(crud.models.LostFound.id == item_id).first()
    if not item:
        raise HTTPException(404, "Item not found")
    return item
