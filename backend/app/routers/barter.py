from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app import crud, schemas
from app.auth import current_actor, require_actor
from app.database import get_db

router = APIRouter(prefix="/barter", tags=["barter"])

@router.post("/barter-intents", response_model=dict)
def create_barter_intent(intent: schemas.BarterIntentCreate, user_id: int = Query(...), actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    edge, match, result = crud.reserve_intent_and_match(db, intent, actor)
    return {
        "barter_intent": schemas.BarterIntentOut.model_validate(edge),
        "match_found": bool(match),
        **({"match": {"id": match.id, "type": match.type, "participants": result["participants"],
                      "explanation": "Exact-category candidate only; all demo participants must accept.",
                      "match_basis": "synthetic_manual_categories", "confidence": None}} if match else
           {"message": "No matching available demo category cycle yet."}),
    }

@router.get("/barter-intents/{user_id}", response_model=list[schemas.BarterIntentOut])
def get_user_barter_intents(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    return crud.get_user_barter_edges(db, actor)
