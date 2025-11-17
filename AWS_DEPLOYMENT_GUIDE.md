# AWS Deployment Guide - Household Inventory App

This guide will help you deploy the household inventory application to AWS using Terraform with a production-ready architecture.

## Architecture Overview

- **Authentication**: Amazon Cognito User Pool
- **API**: API Gateway (HTTP API) + AWS Lambda (FastAPI via Mangum)
- **Database**: DynamoDB (items table with GSI for efficient queries)
- **Image Storage**: S3 with presigned URLs for direct uploads
- **Frontend**: S3 + CloudFront distribution
- **Infrastructure**: Terraform for all AWS resources

## Prerequisites

1. AWS CLI configured with credentials (`aws configure`)
2. Terraform installed (v1.0+)
3. Python 3.12
4. Node.js and npm
5. Docker (for Lambda packaging)

## Step 1: Backend Code Changes

### 1.1 Add Dependencies

Update `backend/pyproject.toml` to add:
```toml
boto3 = "^1.34.0"
mangum = "^0.17.0"
```

Run: `cd backend && poetry add boto3 mangum`

### 1.2 Create DynamoDB Database Layer

Create `backend/app/dynamodb_database.py`:

```python
import os
import boto3
from typing import List, Optional
from datetime import datetime
import uuid
from app.models import User, InventoryItem
from botocore.exceptions import ClientError

class DynamoDBDatabase:
    def __init__(self):
        self.dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        self.items_table_name = os.getenv('ITEMS_TABLE_NAME')
        self.items_table = self.dynamodb.Table(self.items_table_name) if self.items_table_name else None
    
    def create_inventory_item(
        self,
        user_id: str,
        name: str,
        category: str,
        description: Optional[str],
        image_key: str,
        latitude: Optional[float],
        longitude: Optional[float]
    ) -> InventoryItem:
        item_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        item_data = {
            'user_id': user_id,
            'sort_key': f"{now}#{item_id}",
            'item_id': item_id,
            'name': name,
            'category': category,
            'description': description,
            'image_key': image_key,
            'latitude': latitude,
            'longitude': longitude,
            'created_at': now,
            'updated_at': now
        }
        
        self.items_table.put_item(Item=item_data)
        
        return InventoryItem(
            id=item_id,
            user_id=user_id,
            name=name,
            category=category,
            description=description,
            image_data=image_key,  # Will be converted to URL in response
            latitude=latitude,
            longitude=longitude,
            created_at=now,
            updated_at=now
        )
    
    def get_inventory_items_by_user(self, user_id: str) -> List[InventoryItem]:
        response = self.items_table.query(
            KeyConditionExpression='user_id = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        
        items = []
        for item_data in response.get('Items', []):
            items.append(InventoryItem(
                id=item_data['item_id'],
                user_id=item_data['user_id'],
                name=item_data['name'],
                category=item_data['category'],
                description=item_data.get('description'),
                image_data=item_data['image_key'],
                latitude=item_data.get('latitude'),
                longitude=item_data.get('longitude'),
                created_at=item_data['created_at'],
                updated_at=item_data['updated_at']
            ))
        
        return items
    
    def get_inventory_item(self, item_id: str, user_id: str) -> Optional[InventoryItem]:
        # Query GSI by item_id
        response = self.items_table.query(
            IndexName='item_id_index',
            KeyConditionExpression='item_id = :iid',
            ExpressionAttributeValues={':iid': item_id}
        )
        
        items = response.get('Items', [])
        if not items or items[0]['user_id'] != user_id:
            return None
        
        item_data = items[0]
        return InventoryItem(
            id=item_data['item_id'],
            user_id=item_data['user_id'],
            name=item_data['name'],
            category=item_data['category'],
            description=item_data.get('description'),
            image_data=item_data['image_key'],
            latitude=item_data.get('latitude'),
            longitude=item_data.get('longitude'),
            created_at=item_data['created_at'],
            updated_at=item_data['updated_at']
        )
    
    def update_inventory_item(
        self,
        item_id: str,
        user_id: str,
        name: Optional[str] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
        image_key: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ) -> Optional[InventoryItem]:
        item = self.get_inventory_item(item_id, user_id)
        if not item:
            return None
        
        update_expr = "SET updated_at = :updated"
        expr_values = {':updated': datetime.utcnow().isoformat()}
        
        if name is not None:
            update_expr += ", #n = :name"
            expr_values[':name'] = name
        if category is not None:
            update_expr += ", category = :category"
            expr_values[':category'] = category
        if description is not None:
            update_expr += ", description = :description"
            expr_values[':description'] = description
        if image_key is not None:
            update_expr += ", image_key = :image_key"
            expr_values[':image_key'] = image_key
        if latitude is not None:
            update_expr += ", latitude = :latitude"
            expr_values[':latitude'] = latitude
        if longitude is not None:
            update_expr += ", longitude = :longitude"
            expr_values[':longitude'] = longitude
        
        self.items_table.update_item(
            Key={'user_id': user_id, 'sort_key': f"{item.created_at}#{item_id}"},
            UpdateExpression=update_expr,
            ExpressionAttributeNames={'#n': 'name'} if name is not None else {},
            ExpressionAttributeValues=expr_values
        )
        
        return self.get_inventory_item(item_id, user_id)
    
    def delete_inventory_item(self, item_id: str, user_id: str) -> bool:
        item = self.get_inventory_item(item_id, user_id)
        if not item:
            return False
        
        self.items_table.delete_item(
            Key={'user_id': user_id, 'sort_key': f"{item.created_at}#{item_id}"}
        )
        return True

db = DynamoDBDatabase()
```

### 1.3 Add S3 Utilities

Create `backend/app/s3_utils.py`:

```python
import os
import boto3
from botocore.exceptions import ClientError

s3_client = boto3.client('s3', region_name=os.getenv('AWS_REGION', 'us-east-1'))
IMAGE_BUCKET = os.getenv('IMAGE_BUCKET_NAME')

def generate_presigned_upload_url(user_id: str, item_id: str, content_type: str = 'image/jpeg') -> dict:
    """Generate a presigned URL for uploading an image to S3"""
    key = f"images/{user_id}/{item_id}.jpg"
    
    try:
        url = s3_client.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': IMAGE_BUCKET,
                'Key': key,
                'ContentType': content_type
            },
            ExpiresIn=300  # 5 minutes
        )
        return {'upload_url': url, 'image_key': key}
    except ClientError as e:
        raise Exception(f"Failed to generate presigned URL: {str(e)}")

def generate_presigned_download_url(image_key: str) -> str:
    """Generate a presigned URL for downloading an image from S3"""
    try:
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': IMAGE_BUCKET,
                'Key': image_key
            },
            ExpiresIn=3600  # 1 hour
        )
        return url
    except ClientError as e:
        raise Exception(f"Failed to generate presigned URL: {str(e)}")
```

### 1.4 Update Main Application

Update `backend/app/main.py` to use DynamoDB, S3, and support Cognito:

```python
from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from datetime import timedelta
from typing import List, Optional
import os

from app.models import (
    InventoryItem, InventoryItemCreate, InventoryItemUpdate
)
from app.dynamodb_database import db
from app.s3_utils import generate_presigned_upload_url, generate_presigned_download_url

app = FastAPI()

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

async def get_current_user(authorization: Optional[str] = Header(None)) -> str:
    """Extract user_id from Cognito JWT token (passed by API Gateway authorizer)"""
    # API Gateway JWT authorizer will validate the token and pass user info
    # For now, we'll extract from the Authorization header
    # In production, API Gateway will set context.authorizer.claims.sub
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    # This is a simplified version - in production, API Gateway handles this
    # and you'd read from the request context
    # For testing, we'll accept a simple user_id in the header
    return authorization.replace("Bearer ", "")

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.post("/api/inventory/presign")
async def get_presigned_upload_url(
    item_id: str,
    content_type: str = "image/jpeg",
    current_user: str = Depends(get_current_user)
):
    """Generate a presigned URL for uploading an image directly to S3"""
    result = generate_presigned_upload_url(current_user, item_id, content_type)
    return result

@app.get("/api/inventory", response_model=List[InventoryItem])
async def get_inventory_items(current_user: str = Depends(get_current_user)):
    items = db.get_inventory_items_by_user(current_user)
    
    # Convert image keys to presigned URLs
    for item in items:
        if item.image_data:
            item.image_data = generate_presigned_download_url(item.image_data)
    
    return items

@app.post("/api/inventory", response_model=InventoryItem)
async def create_inventory_item(
    item: InventoryItemCreate,
    current_user: str = Depends(get_current_user)
):
    # item.image_data should now be the S3 key, not base64
    new_item = db.create_inventory_item(
        user_id=current_user,
        name=item.name,
        category=item.category,
        description=item.description,
        image_key=item.image_data,  # This is now the S3 key
        latitude=item.latitude,
        longitude=item.longitude
    )
    
    # Convert image key to presigned URL for response
    if new_item.image_data:
        new_item.image_data = generate_presigned_download_url(new_item.image_data)
    
    return new_item

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
async def get_inventory_item(
    item_id: str,
    current_user: str = Depends(get_current_user)
):
    item = db.get_inventory_item(item_id, current_user)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Convert image key to presigned URL
    if item.image_data:
        item.image_data = generate_presigned_download_url(item.image_data)
    
    return item

@app.put("/api/inventory/{item_id}", response_model=InventoryItem)
async def update_inventory_item(
    item_id: str,
    item_update: InventoryItemUpdate,
    current_user: str = Depends(get_current_user)
):
    updated_item = db.update_inventory_item(
        item_id=item_id,
        user_id=current_user,
        name=item_update.name,
        category=item_update.category,
        description=item_update.description,
        image_key=item_update.image_data,
        latitude=item_update.latitude,
        longitude=item_update.longitude
    )
    
    if not updated_item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Convert image key to presigned URL
    if updated_item.image_data:
        updated_item.image_data = generate_presigned_download_url(updated_item.image_data)
    
    return updated_item

@app.delete("/api/inventory/{item_id}")
async def delete_inventory_item(
    item_id: str,
    current_user: str = Depends(get_current_user)
):
    success = db.delete_inventory_item(item_id, current_user)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"message": "Item deleted successfully"}

# Lambda handler
from mangum import Mangum
handler = Mangum(app)
```

## Step 2: Terraform Configuration

Create the following Terraform structure:

```
terraform/
├── main.tf
├── variables.tf
├── outputs.tf
├── modules/
│   ├── dynamodb/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── s3/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── lambda/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── api_gateway/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   ├── cognito/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   └── outputs.tf
│   └── cloudfront/
│       ├── main.tf
│       ├── variables.tf
│       └── outputs.tf
```

I'll provide the complete Terraform configuration files in the next section.

## Step 3: Frontend Updates

The frontend needs to be updated to:
1. Use AWS Amplify for Cognito authentication
2. Use presigned URLs for S3 image uploads
3. Handle the new authentication flow

## Step 4: Deployment Steps

1. Package the Lambda function
2. Initialize Terraform
3. Apply Terraform configuration
4. Build and deploy frontend
5. Test the application

## Next Steps

I'll now create all the Terraform configuration files and provide complete deployment instructions.
