from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from typing import List

from app.models import (
    UserCreate, UserLogin, Token, InventoryItem,
    InventoryItemCreate, InventoryItemUpdate
)
from app.auth import (
    verify_password, get_password_hash, create_access_token,
    get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
)
from app.database import db

app = FastAPI()

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.post("/api/auth/register", response_model=Token)
async def register(user: UserCreate):
    existing_user = db.get_user_by_email(user.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    password_hash = get_password_hash(user.password)
    new_user = db.create_user(user.email, password_hash)
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": new_user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.get_user_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/inventory", response_model=List[InventoryItem])
async def get_inventory_items(current_user: str = Depends(get_current_user)):
    user = db.get_user_by_email(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    items = db.get_inventory_items_by_user(user.id)
    return items

@app.post("/api/inventory", response_model=InventoryItem)
async def create_inventory_item(
    item: InventoryItemCreate,
    current_user: str = Depends(get_current_user)
):
    user = db.get_user_by_email(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    new_item = db.create_inventory_item(
        user_id=user.id,
        name=item.name,
        category=item.category,
        description=item.description,
        image_data=item.image_data,
        latitude=item.latitude,
        longitude=item.longitude
    )
    
    return new_item

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
async def get_inventory_item(
    item_id: str,
    current_user: str = Depends(get_current_user)
):
    user = db.get_user_by_email(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    item = db.get_inventory_item(item_id, user.id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return item

@app.put("/api/inventory/{item_id}", response_model=InventoryItem)
async def update_inventory_item(
    item_id: str,
    item_update: InventoryItemUpdate,
    current_user: str = Depends(get_current_user)
):
    user = db.get_user_by_email(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    updated_item = db.update_inventory_item(
        item_id=item_id,
        user_id=user.id,
        name=item_update.name,
        category=item_update.category,
        description=item_update.description,
        image_data=item_update.image_data,
        latitude=item_update.latitude,
        longitude=item_update.longitude
    )
    
    if not updated_item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return updated_item

@app.delete("/api/inventory/{item_id}")
async def delete_inventory_item(
    item_id: str,
    current_user: str = Depends(get_current_user)
):
    user = db.get_user_by_email(current_user)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    success = db.delete_inventory_item(item_id, user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"message": "Item deleted successfully"}
