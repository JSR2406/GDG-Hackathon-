from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import text
from app import models
from PIL import Image, UnidentifiedImageError
from app import crud, schemas
from app.auth import current_actor, require_actor
from app.database import get_db
from app.services.gemini_agent import get_gemini_analyzer

router = APIRouter(prefix="/items", tags=["items"])
MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 4_000_000
IMAGE_TYPES = {"image/png": "PNG", "image/jpeg": "JPEG"}

@router.post("/users/{user_id}/items", response_model=schemas.ItemOut)
def create_item(user_id: int, item: schemas.ItemCreate, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    db.execute(text("BEGIN IMMEDIATE"))
    if not crud.get_user(db, actor):
        raise HTTPException(401, "Demo session expired")
    if db.query(models.Item).filter_by(owner_id=actor).count() >= 50:
        db.rollback()
        raise HTTPException(429, "Synthetic listing capacity reached")
    return crud.create_item(db, item, actor)

@router.post("/users/{user_id}/items/upload-photo", response_model=schemas.ImageAnalysisResponse)
async def check_synthetic_photo(user_id: int, file: UploadFile = File(...),
                                consent_synthetic: bool = Form(False),
                                actor: int = Depends(current_actor)):
    """Validate a consented synthetic fixture in memory, without storing or inferring."""
    try:
        require_actor(user_id, actor)
        if not consent_synthetic:
            raise HTTPException(400, "Explicit synthetic-fixture consent is required")
        if file.content_type not in IMAGE_TYPES:
            raise HTTPException(415, "Only synthetic PNG or JPEG fixtures are accepted")
        data = await file.read(MAX_BYTES + 1)
        if not data or len(data) > MAX_BYTES:
            raise HTTPException(413, "Synthetic image fixture exceeds 2 MiB or is empty")
        try:
            with Image.open(BytesIO(data)) as image:
                if image.format != IMAGE_TYPES[file.content_type] or image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
                    raise HTTPException(400, "Image type or dimensions invalid")
                image.verify()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            raise HTTPException(400, "Invalid image fixture")
        return get_gemini_analyzer().unknown_result()
    finally:
        await file.close()

@router.get("/users/{user_id}/items", response_model=list[schemas.ItemOut])
def get_user_items(user_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    require_actor(user_id, actor)
    return crud.get_user_items(db, actor)

@router.get("/{item_id}", response_model=schemas.ItemOut)
def get_item(item_id: int, actor: int = Depends(current_actor), db: Session = Depends(get_db)):
    item = crud.get_item(db, item_id)
    if not item or item.owner_id != actor:
        raise HTTPException(404, "Item not found")
    return item
