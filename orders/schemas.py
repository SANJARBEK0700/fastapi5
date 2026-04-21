from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from orders.models import OrderStatus


# ============== PRODUCT ==============

class ProductCreateSchema(BaseModel):
    name: str
    description: Optional[str] = None
    price: float = Field(gt=0, description="Narx 0 dan katta bo'lishi kerak")
    stock: int = Field(ge=0, default=0)

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "iPhone 15 Pro",
                "description": "Apple iPhone 15 Pro 256GB",
                "price": 1299.99,
                "stock": 10
            }
        }
    }


class ProductUpdateSchema(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, gt=0)
    stock: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class ProductOutSchema(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    stock: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ============== CART ==============

class CartItemAddSchema(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, default=1)

    model_config = {
        "json_schema_extra": {
            "example": {"product_id": 1, "quantity": 2}
        }
    }


class CartItemUpdateSchema(BaseModel):
    quantity: int = Field(gt=0)


class CartItemOutSchema(BaseModel):
    id: int
    product_id: int
    product_name: str
    price: float
    quantity: int
    subtotal: float

    model_config = {"from_attributes": True}


class CartOutSchema(BaseModel):
    id: int
    user_id: int
    items: List[CartItemOutSchema]
    total_items: int
    total_price: float


# ============== ORDER ==============

class OrderCreateSchema(BaseModel):
    """Savatdan buyurtma yaratish uchun"""
    shipping_address: str = Field(min_length=5, max_length=500)
    phone: str = Field(min_length=5, max_length=30)
    note: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "shipping_address": "Toshkent sh., Chilonzor tumani, 5-kvartira, 12-uy",
                "phone": "+998901234567",
                "note": "Kechqurun yetkazib bersangiz"
            }
        }
    }


class OrderStatusUpdateSchema(BaseModel):
    status: OrderStatus

    model_config = {
        "json_schema_extra": {"example": {"status": "paid"}}
    }


class OrderItemOutSchema(BaseModel):
    id: int
    product_id: Optional[int] = None
    product_name: str
    price: float
    quantity: int
    subtotal: float

    model_config = {"from_attributes": True}


class OrderOutSchema(BaseModel):
    id: int
    user_id: Optional[int] = None
    total_price: float
    status: OrderStatus
    shipping_address: Optional[str] = None
    phone: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOutSchema]

    model_config = {"from_attributes": True}
