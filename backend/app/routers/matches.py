from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app import crud
from app.auth import current_actor, require_actor
from app.database import get_db
import json

router = APIRouter(prefix="/matches", tags=["matches"])

@router.get("/{user_id}")
def get_user_matches(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    return [{
        "id": match.id,
        "type": match.type,
        "participants": json.loads(match.participants),
        "status": match.status,
        "created_at": match.created_at,
        "accepted_by": json.loads(match.accepted_by or "[]"),
        "demo_only": True,
    } for match in crud.get_user_matches(db, actor)]

@router.post("/{match_id}/accept")
def accept_match(match_id: int, user_id: int = Query(...), actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    match = crud.accept_match(db, match_id, actor)
    return {
        "match_id": match_id,
        "status": match.status,
        "accepted_by": json.loads(match.accepted_by),
        "demo_only": True,
        "message": "Synthetic consent cycle completed; demo points recorded. No physical exchange or environmental impact verified."
        if match.status == "completed" else "Demo consent recorded. Waiting for other participants.",
    }
