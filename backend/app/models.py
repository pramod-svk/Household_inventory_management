from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
import uuid

class User(BaseModel):
    id: str
    email: EmailStr
    password_hash: str
    created_at: datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class InventoryItem(BaseModel):
    id: str
    user_id: str
    name: str
    category: str
    description: Optional[str] = None
    image_data: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    created_at: datetime
    updated_at: datetime

class InventoryItemCreate(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    image_data: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    image_data: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
