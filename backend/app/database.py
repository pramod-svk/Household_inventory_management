from typing import Dict, List, Optional
from datetime import datetime
import uuid
from app.models import User, InventoryItem

class InMemoryDatabase:
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.inventory_items: Dict[str, InventoryItem] = {}
        self.user_emails: Dict[str, str] = {}
    
    def create_user(self, email: str, password_hash: str) -> User:
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=email,
            password_hash=password_hash,
            created_at=datetime.utcnow()
        )
        self.users[user_id] = user
        self.user_emails[email] = user_id
        return user
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        user_id = self.user_emails.get(email)
        if user_id:
            return self.users.get(user_id)
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)
    
    def create_inventory_item(
        self,
        user_id: str,
        name: str,
        category: str,
        description: Optional[str],
        image_data: str,
        latitude: Optional[float],
        longitude: Optional[float]
    ) -> InventoryItem:
        item_id = str(uuid.uuid4())
        now = datetime.utcnow()
        item = InventoryItem(
            id=item_id,
            user_id=user_id,
            name=name,
            category=category,
            description=description,
            image_data=image_data,
            latitude=latitude,
            longitude=longitude,
            created_at=now,
            updated_at=now
        )
        self.inventory_items[item_id] = item
        return item
    
    def get_inventory_items_by_user(self, user_id: str) -> List[InventoryItem]:
        return [
            item for item in self.inventory_items.values()
            if item.user_id == user_id
        ]
    
    def get_inventory_item(self, item_id: str, user_id: str) -> Optional[InventoryItem]:
        item = self.inventory_items.get(item_id)
        if item and item.user_id == user_id:
            return item
        return None
    
    def update_inventory_item(
        self,
        item_id: str,
        user_id: str,
        name: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
        image_data: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ) -> Optional[InventoryItem]:
        item = self.get_inventory_item(item_id, user_id)
        if not item:
            return None
        
        if name is not None:
            item.name = name
        if category is not None:
            item.category = category
        if description is not None:
            item.description = description
        if image_data is not None:
            item.image_data = image_data
        if latitude is not None:
            item.latitude = latitude
        if longitude is not None:
            item.longitude = longitude
        
        item.updated_at = datetime.utcnow()
        self.inventory_items[item_id] = item
        return item
    
    def delete_inventory_item(self, item_id: str, user_id: str) -> bool:
        item = self.get_inventory_item(item_id, user_id)
        if item:
            del self.inventory_items[item_id]
            return True
        return False

db = InMemoryDatabase()
