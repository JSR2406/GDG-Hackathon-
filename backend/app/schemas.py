from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional, List, Literal
from datetime import datetime
import re

def reject_contact_details(value):
    if value is not None and ("@" in value or re.search(r"\d{7,}", value)):
        raise ValueError("Do not include contact or identification details in synthetic demo text.")
    return value

# User Schemas
class UserCreate(BaseModel):
    name: str
    email: str
    semester: int = Field(ge=1, le=8)
    department: str
    hostel: str

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    semester: int
    department: str
    hostel: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class DemoSessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consent_synthetic: Literal[True]

class DemoParticipant(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str

class DemoSessionOut(DemoParticipant):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    demo_only: Literal[True] = True

Category = Literal["textbook", "lab equipment", "drafting tools", "stationery", "clothing", "electronics", "dorm essentials", "accessories", "general"]

# Item Schemas
class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    category: Category
    condition: Literal["excellent", "good", "fair", "poor", "unknown"]
    consent_synthetic: Literal[True]
    department: Optional[str] = None
    photo_url: Literal[None] = None
    _no_contact = field_validator("name", "department")(reject_contact_details)


class ItemOut(BaseModel):
    id: int
    owner_id: int
    name: str
    category: str
    condition: str
    department: Optional[str]
    photo_url: Optional[str]
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# Barter Intent Schemas
class BarterIntentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: int = Field(gt=0)
    want_category: Category
    want_description: Optional[str] = Field(None, max_length=300)
    emergency: bool = False
    _no_contact = field_validator("want_description")(reject_contact_details)


class BarterIntentOut(BaseModel):
    id: int
    user_id: int
    item_id: int
    want_category: str
    want_description: Optional[str]
    emergency: bool
    active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Match Schemas
class MatchParticipant(BaseModel):
    user_id: int
    user_name: str
    item_id: int
    item_name: str
    wants: str

class MatchOut(BaseModel):
    id: int
    type: str
    participants: List[MatchParticipant]
    status: str
    created_at: datetime
    explanation: Optional[str] = None
    flow: Optional[str] = None
    
    class Config:
        from_attributes = True

# Lost & Found Schemas
class LostFoundCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_name: str = Field(min_length=1, max_length=120)
    category: Category
    description: Optional[str] = Field(None, max_length=300)
    type: Literal["lost", "found"]
    photo_url: Literal[None] = None
    consent_synthetic: Literal[True]
    _no_contact = field_validator("item_name", "description")(reject_contact_details)


class LostFoundOut(BaseModel):
    id: int
    user_id: int
    item_name: str
    category: str
    description: Optional[str]
    type: str
    photo_url: Optional[str]
    active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Eco Credit Schemas
class EcoCreditOut(BaseModel):
    id: int
    user_id: int
    amount: int
    reason: str
    match_id: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserStatsOut(BaseModel):
    user_id: int
    user_name: str
    total_eco_credits: int
    total_swaps: int
    active_items: int
    pending_matches: int
    
    class Config:
        from_attributes = True

# Disabled vision provider: honest abstention instead of fabricated confidence.
class ImageAnalysisResponse(BaseModel):
    status: Literal["unknown"]
    source: Literal["provider_disabled"]
    item_name: None = None
    category: None = None
    condition: None = None
    confidence: None = None
    suggested_wants: list[str] = []
    message: str
