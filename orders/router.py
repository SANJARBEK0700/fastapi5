from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette import status
from datetime import datetime
from typing import List, Optional

from database import get_db
from users.models import User
from users.router import get_current_user
from orders.models import Product, Cart, CartItem, Order, OrderItem, OrderStatus
from orders.schemas import (
    ProductCreateSchema, ProductUpdateSchema, ProductOutSchema,
    CartItemAddSchema, CartItemUpdateSchema,
    OrderCreateSchema, OrderStatusUpdateSchema,
)

router = APIRouter(prefix='/orders', tags=['orders'])


# ================================================================
#  YORDAMCHI FUNKSIYALAR
# ================================================================

def get_or_create_cart(db: Session, user_id: int) -> Cart:
    """Foydalanuvchining savatini olish, bo'lmasa yaratish"""
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def serialize_cart_item(item: CartItem) -> dict:
    return {
        "id": item.id,
        "product_id": item.product_id,
        "product_name": item.product.name if item.product else "O'chirilgan mahsulot",
        "price": item.product.price if item.product else 0,
        "quantity": item.quantity,
        "subtotal": round((item.product.price if item.product else 0) * item.quantity, 2),
    }


def serialize_cart(cart: Cart) -> dict:
    items = [serialize_cart_item(i) for i in cart.items]
    total_price = round(sum(i["subtotal"] for i in items), 2)
    total_items = sum(i["quantity"] for i in items)
    return {
        "id": cart.id,
        "user_id": cart.user_id,
        "items": items,
        "total_items": total_items,
        "total_price": total_price,
    }


def serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "user_id": order.user_id,
        "total_price": order.total_price,
        "status": order.status.value if order.status else None,
        "shipping_address": order.shipping_address,
        "phone": order.phone,
        "note": order.note,
        "created_at": str(order.created_at),
        "updated_at": str(order.updated_at),
        "items": [
            {
                "id": oi.id,
                "product_id": oi.product_id,
                "product_name": oi.product_name,
                "price": oi.price,
                "quantity": oi.quantity,
                "subtotal": oi.subtotal,
            }
            for oi in order.items
        ],
    }


# ================================================================
#  PRODUCT ENDPOINTLAR
# ================================================================

@router.post('/products', status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mahsulot qo'shish (faqat staff)"""
    if not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Faqat admin mahsulot qo'sha oladi")

    product = Product(
        name=data.name,
        description=data.description,
        price=data.price,
        stock=data.stock,
    )
    db.add(product)
    db.commit()
    db.refresh(product)

    return JSONResponse(status_code=201, content={
        "status": 201,
        "message": "Mahsulot yaratildi",
        "data": {
            "id": product.id,
            "name": product.name,
            "price": product.price,
            "stock": product.stock,
        },
    })


@router.get('/products')
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Mahsulotlar ro'yxati (hamma ko'ra oladi)"""
    q = db.query(Product).filter(Product.is_active == True)
    if search:
        q = q.filter(Product.name.ilike(f"%{search}%"))

    total = q.count()
    products = q.offset(skip).limit(limit).all()

    return JSONResponse(content={
        "status": 200,
        "total": total,
        "data": [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "stock": p.stock,
            }
            for p in products
        ],
    })


@router.get('/products/{product_id}')
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id, Product.is_active == True).first()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    return JSONResponse(content={
        "status": 200,
        "data": {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock,
            "created_at": str(product.created_at),
        },
    })


@router.patch('/products/{product_id}')
def update_product(
    product_id: int,
    data: ProductUpdateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mahsulotni tahrirlash (faqat staff)"""
    if not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Faqat admin tahrirlay oladi")

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)
    product.updated_at = datetime.now()

    db.commit()
    db.refresh(product)

    return JSONResponse(content={"status": 200, "message": "Mahsulot yangilandi"})


@router.delete('/products/{product_id}')
def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mahsulotni o'chirish (soft delete — is_active=False)"""
    if not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Faqat admin o'chira oladi")

    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    product.is_active = False
    product.updated_at = datetime.now()
    db.commit()

    return JSONResponse(content={"status": 200, "message": "Mahsulot o'chirildi"})


# ================================================================
#  CART ENDPOINTLAR
# ================================================================

@router.get('/cart')
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Joriy foydalanuvchining savatini olish"""
    cart = get_or_create_cart(db, current_user.id)
    return JSONResponse(content={"status": 200, "data": serialize_cart(cart)})


@router.post('/cart/items', status_code=status.HTTP_201_CREATED)
def add_to_cart(
    data: CartItemAddSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Savatga mahsulot qo'shish. Agar mavjud bo'lsa — miqdor oshadi"""
    product = db.query(Product).filter(
        Product.id == data.product_id, Product.is_active == True
    ).first()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    if product.stock < data.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"Omborda yetarli emas. Mavjud: {product.stock}"
        )

    cart = get_or_create_cart(db, current_user.id)

    # agar shu mahsulot allaqachon cartda bo'lsa — quantity qo'shamiz
    existing = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.product_id == data.product_id,
    ).first()

    if existing:
        new_qty = existing.quantity + data.quantity
        if product.stock < new_qty:
            raise HTTPException(
                status_code=400,
                detail=f"Omborda {product.stock} dona bor, savatda esa {existing.quantity} ta"
            )
        existing.quantity = new_qty
    else:
        db.add(CartItem(
            cart_id=cart.id,
            product_id=product.id,
            quantity=data.quantity,
        ))

    cart.updated_at = datetime.now()
    db.commit()
    db.refresh(cart)

    return JSONResponse(status_code=201, content={
        "status": 201,
        "message": "Savatga qo'shildi",
        "data": serialize_cart(cart),
    })


@router.patch('/cart/items/{item_id}')
def update_cart_item(
    item_id: int,
    data: CartItemUpdateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Savatdagi mahsulot miqdorini o'zgartirish"""
    cart = get_or_create_cart(db, current_user.id)

    item = db.query(CartItem).filter(
        CartItem.id == item_id, CartItem.cart_id == cart.id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Savatdagi element topilmadi")

    if item.product and item.product.stock < data.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"Omborda yetarli emas. Mavjud: {item.product.stock}"
        )

    item.quantity = data.quantity
    cart.updated_at = datetime.now()
    db.commit()
    db.refresh(cart)

    return JSONResponse(content={
        "status": 200,
        "message": "Miqdor yangilandi",
        "data": serialize_cart(cart),
    })


@router.delete('/cart/items/{item_id}')
def remove_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Savatdan mahsulotni olib tashlash"""
    cart = get_or_create_cart(db, current_user.id)

    item = db.query(CartItem).filter(
        CartItem.id == item_id, CartItem.cart_id == cart.id
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Savatdagi element topilmadi")

    db.delete(item)
    cart.updated_at = datetime.now()
    db.commit()

    return JSONResponse(content={"status": 200, "message": "Savatdan o'chirildi"})


@router.delete('/cart/clear')
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Savatni butunlay bo'shatish"""
    cart = get_or_create_cart(db, current_user.id)
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()
    cart.updated_at = datetime.now()
    db.commit()

    return JSONResponse(content={"status": 200, "message": "Savat bo'shatildi"})


# ================================================================
#  ORDER ENDPOINTLAR
# ================================================================

@router.post('/checkout', status_code=status.HTTP_201_CREATED)
def checkout(
    data: OrderCreateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Savatdagi mahsulotlardan buyurtma yaratish.
    - Stock tekshiriladi
    - OrderItem sifatida snapshot olinadi (narx/nom)
    - Productlarning stocki kamaytiriladi
    - Savat tozalanadi
    """
    cart = get_or_create_cart(db, current_user.id)

    if not cart.items:
        raise HTTPException(status_code=400, detail="Savat bo'sh")

    # avval hammasini tekshiramiz
    for item in cart.items:
        if not item.product or not item.product.is_active:
            raise HTTPException(
                status_code=400,
                detail=f"Savatdagi ba'zi mahsulotlar endi mavjud emas"
            )
        if item.product.stock < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"'{item.product.name}' omborda yetarli emas (mavjud: {item.product.stock})"
            )

    # orderni yaratamiz
    order = Order(
        user_id=current_user.id,
        status=OrderStatus.PENDING,
        shipping_address=data.shipping_address,
        phone=data.phone,
        note=data.note,
        total_price=0.0,
    )
    db.add(order)
    db.flush()   # id olish uchun

    total = 0.0
    for item in cart.items:
        subtotal = round(item.product.price * item.quantity, 2)
        total += subtotal

        db.add(OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            product_name=item.product.name,
            price=item.product.price,
            quantity=item.quantity,
        ))

        # stockni kamaytirish
        item.product.stock -= item.quantity

    order.total_price = round(total, 2)

    # savatni tozalaymiz
    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete()

    db.commit()
    db.refresh(order)

    return JSONResponse(status_code=201, content={
        "status": 201,
        "message": "Buyurtma yaratildi",
        "data": serialize_order(order),
    })


@router.get('/my')
def my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Foydalanuvchining barcha buyurtmalari"""
    orders = db.query(Order).filter(Order.user_id == current_user.id) \
        .order_by(Order.created_at.desc()).all()

    return JSONResponse(content={
        "status": 200,
        "total": len(orders),
        "data": [serialize_order(o) for o in orders],
    })


@router.get('/{order_id}')
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bitta buyurtmaning to'liq ma'lumoti"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")

    # egasi yoki admin ko'ra oladi
    if order.user_id != current_user.id and not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")

    return JSONResponse(content={"status": 200, "data": serialize_order(order)})


@router.patch('/{order_id}/cancel')
def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Buyurtmani bekor qilish.
    Faqat PENDING yoki PAID statusidagi buyurtmalarni bekor qilish mumkin.
    Stock qaytariladi.
    """
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")

    if order.user_id != current_user.id and not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Ruxsat yo'q")

    if order.status not in (OrderStatus.PENDING, OrderStatus.PAID):
        raise HTTPException(
            status_code=400,
            detail=f"'{order.status.value}' holatidagi buyurtmani bekor qilib bo'lmaydi"
        )

    # stockni qaytaramiz
    for oi in order.items:
        if oi.product:
            oi.product.stock += oi.quantity

    order.status = OrderStatus.CANCELLED
    order.updated_at = datetime.now()
    db.commit()
    db.refresh(order)

    return JSONResponse(content={
        "status": 200,
        "message": "Buyurtma bekor qilindi",
        "data": serialize_order(order),
    })


# ---------- ADMIN ENDPOINTLAR ----------

@router.get('/')
def list_all_orders(
    order_status: Optional[OrderStatus] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Barcha buyurtmalar ro'yxati (faqat admin)"""
    if not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Faqat admin ko'ra oladi")

    q = db.query(Order)
    if order_status:
        q = q.filter(Order.status == order_status)

    orders = q.order_by(Order.created_at.desc()).all()

    return JSONResponse(content={
        "status": 200,
        "total": len(orders),
        "data": [serialize_order(o) for o in orders],
    })


@router.patch('/{order_id}/status')
def update_order_status(
    order_id: int,
    data: OrderStatusUpdateSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Buyurtma statusini o'zgartirish (faqat admin)"""
    if not current_user.is_staff:
        raise HTTPException(status_code=403, detail="Faqat admin status o'zgartira oladi")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")

    order.status = data.status
    order.updated_at = datetime.now()
    db.commit()
    db.refresh(order)

    return JSONResponse(content={
        "status": 200,
        "message": f"Status '{data.status.value}' ga o'zgartirildi",
        "data": serialize_order(order),
    })
