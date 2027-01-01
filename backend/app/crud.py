from sqlalchemy.orm import Session
from sqlalchemy import text
from fastapi import HTTPException
from app import models, schemas
import json
from typing import List, Optional
from datetime import datetime

# ==================== USER CRUD ====================
def create_user(db: Session, user: schemas.UserCreate):
    db_user = models.User(**user.model_dump())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

def get_all_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()

# ==================== ITEM CRUD ====================
def create_item(db: Session, item: schemas.ItemCreate, owner_id: int):
    db_item = models.Item(**item.model_dump(exclude={"consent_synthetic"}), owner_id=owner_id)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

def get_item(db: Session, item_id: int):
    return db.query(models.Item).filter(models.Item.id == item_id).first()

def get_user_items(db: Session, user_id: int):
    return db.query(models.Item).filter(models.Item.owner_id == user_id).all()

def update_item_status(db: Session, item_id: int, status: str):
    db_item = get_item(db, item_id)
    if db_item:
        db_item.status = status
        db.commit()
        db.refresh(db_item)
    return db_item

# ==================== BARTER EDGE CRUD ====================
def create_barter_edge(db: Session, barter: schemas.BarterIntentCreate, user_id: int):
    db_barter = models.BarterEdge(**barter.model_dump(), user_id=user_id)
    db.add(db_barter)
    db.commit()
    db.refresh(db_barter)
    return db_barter

def get_active_barter_edges(db: Session):
    return db.query(models.BarterEdge).join(models.Item).filter(models.BarterEdge.active == True, models.Item.status == "available", models.Item.owner_id == models.BarterEdge.user_id).order_by(models.BarterEdge.id).limit(200).all()

def get_user_barter_edges(db: Session, user_id: int):
    return db.query(models.BarterEdge).join(models.Item).filter(
        models.BarterEdge.user_id == user_id,
        models.BarterEdge.active == True,
        models.Item.status == "available",
        models.Item.owner_id == user_id,
    ).order_by(models.BarterEdge.id).limit(200).all()

def deactivate_barter_edge(db: Session, edge_id: int):
    db_edge = db.query(models.BarterEdge).filter(models.BarterEdge.id == edge_id).first()
    if db_edge:
        db_edge.active = False
        db.commit()
        db.refresh(db_edge)
    return db_edge

# ==================== MATCH CRUD ====================
def create_match(db: Session, user_id: int, match_type: str, participants: List[dict]):
    """Create a new match with participants as JSON"""
    db_match = models.Match(
        user_id=user_id,
        type=match_type,
        participants=json.dumps(participants),
        status="pending",
        accepted_by=json.dumps([])
    )
    db.add(db_match)
    db.commit()
    db.refresh(db_match)
    return db_match

def get_match(db: Session, match_id: int):
    return db.query(models.Match).filter(models.Match.id == match_id).first()

def get_user_matches(db: Session, user_id: int):
    return [match for match in db.query(models.Match).order_by(models.Match.id).all()
            if any(participant.get("user_id") == user_id for participant in json.loads(match.participants))]

def reserve_intent_and_match(db: Session, intent: schemas.BarterIntentCreate, actor_id: int):
    from app.services.matching_engine import run_matching
    # SQLite single-node pilot: serialize intent creation + reservation.
    db.execute(text("BEGIN IMMEDIATE"))
    try:
        item = get_item(db, intent.item_id)
        if not item or item.owner_id != actor_id:
            raise HTTPException(404, "Owned item not found")
        if item.status != "available":
            raise HTTPException(409, "Item is already reserved or has completed a demo swap")
        if db.query(models.BarterEdge).filter_by(item_id=item.id, active=True).first():
            raise HTTPException(409, "Item already has an active intent")
        if db.query(models.BarterEdge).filter_by(active=True).count() >= 200:
            raise HTTPException(429, "Demo intent capacity reached")
        edge = models.BarterEdge(**intent.model_dump(), user_id=actor_id)
        db.add(edge)
        db.flush()
        match_result = run_matching(db, actor_id)
        match = None
        if match_result:
            participants = match_result["participants"]
            item_ids = [p["item_id"] for p in participants]
            user_ids = [p["user_id"] for p in participants]
            if len(participants) not in (2, 3) or len(set(item_ids)) != len(participants) or len(set(user_ids)) != len(participants):
                raise HTTPException(409, "Invalid demo match participants")
            for participant in participants:
                reserved = get_item(db, participant["item_id"])
                if not reserved or reserved.status != "available" or reserved.owner_id != participant["user_id"]:
                    raise HTTPException(409, "Demo match item unavailable")
                reserved.status = "in_swap"
                db.query(models.BarterEdge).filter_by(item_id=reserved.id, active=True).update({"active": False})
            match = models.Match(user_id=actor_id, type=match_result["type"], participants=json.dumps(participants),
                                 status="pending", accepted_by=json.dumps([]))
            db.add(match)
        db.commit()
        db.refresh(edge)
        if match:
            db.refresh(match)
        return edge, match, match_result
    except Exception:
        db.rollback()
        raise


def accept_match(db: Session, match_id: int, user_id: int):
    """Each participant independently accepts a demo reservation; credits exactly once."""
    db.execute(text("BEGIN IMMEDIATE"))
    try:
        match = get_match(db, match_id)
        if not match:
            raise HTTPException(404, "Match not found")
        participants = json.loads(match.participants)
        actor_ids = {p["user_id"] for p in participants}
        if user_id not in actor_ids:
            raise HTTPException(403, "Not a participant in this demo match")
        if match.status == "completed":
            db.commit()
            return match  # exact retry cannot award again
        if match.status != "pending":
            raise HTTPException(409, "Match is not pending")
        accepted = set(json.loads(match.accepted_by or "[]"))
        accepted.add(user_id)
        match.accepted_by = json.dumps(sorted(accepted))
        if accepted == actor_ids:
            for participant in participants:
                item = get_item(db, participant["item_id"])
                if not item or item.status != "in_swap" or item.owner_id != participant["user_id"]:
                    raise HTTPException(409, "Reserved item no longer available")
                item.status = "swapped"  # records synthetic consent, not physical ownership transfer
                db.add(models.EcoCredit(user_id=participant["user_id"], amount=10,
                           reason="Completed synthetic consent cycle (demo points only)", match_id=match_id))
            match.status = "completed"
        db.commit()
        db.refresh(match)
        return match
    except Exception:
        db.rollback()
        raise

# ==================== LOST & FOUND CRUD ====================
def create_lost_found(db: Session, lost_found: schemas.LostFoundCreate, user_id: int):
    db_lost_found = models.LostFound(**lost_found.model_dump(exclude={"consent_synthetic"}), user_id=user_id)
    db.add(db_lost_found)
    db.commit()
    db.refresh(db_lost_found)
    return db_lost_found

def get_lost_found_items(db: Session, type_filter: Optional[str] = None):
    query = db.query(models.LostFound).filter(models.LostFound.active == True)
    if type_filter:
        query = query.filter(models.LostFound.type == type_filter)
    return query.all()

def get_lost_found_by_category(db: Session, category: str):
    return db.query(models.LostFound).filter(
        models.LostFound.category == category,
        models.LostFound.active == True
    ).all()

# ==================== ECO CREDIT CRUD ====================
def award_eco_credit(db: Session, user_id: int, amount: int, reason: str, match_id: Optional[int] = None):
    """Award eco credits to a user"""
    db_credit = models.EcoCredit(
        user_id=user_id,
        amount=amount,
        reason=reason,
        match_id=match_id
    )
    db.add(db_credit)
    db.commit()
    db.refresh(db_credit)
    return db_credit

def get_user_total_eco_credits(db: Session, user_id: int) -> int:
    """Get total eco credits for a user"""
    credits = db.query(models.EcoCredit).filter(models.EcoCredit.user_id == user_id).all()
    return sum(credit.amount for credit in credits)

def get_user_stats(db: Session, user_id: int):
    """Get comprehensive user statistics"""
    user = get_user(db, user_id)
    if not user:
        return None
    
    total_credits = get_user_total_eco_credits(db, user_id)
    visible_matches = get_user_matches(db, user_id)
    total_swaps = sum(m.status == "completed" for m in visible_matches)
    active_items = db.query(models.Item).filter(
        models.Item.owner_id == user_id,
        models.Item.status == "available"
    ).count()
    pending_matches = sum(m.status == "pending" for m in visible_matches)

    return {
        "user_id": user_id,
        "user_name": user.name,
        "total_eco_credits": total_credits,
        "total_swaps": total_swaps,
        "active_items": active_items,
        "pending_matches": pending_matches
    }
