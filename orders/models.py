from database import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum


class OrderStatus(str, enum.Enum):
    PENDING = "pending"        # buyurtma qabul qilindi, to'lanmagan
    PAID = "paid"              # to'landi
    SHIPPED = "shipped"        # yuborildi
    DELIVERED = "delivered"    # yetkazildi
    CANCELLED = "cancelled"    # bekor qilindi


class Product(Base):
    """Mahsulot modeli - cart va orderda ishlatiladi"""
    __tablename__ = 'product'

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)           # omborda nechta bor
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    # relationship
    cart_items = relationship("CartItem", back_populates="product", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="product")

    def __repr__(self):
        return self.name


class Cart(Base):
    """Foydalanuvchi savati - bitta user uchun bitta cart"""
    __tablename__ = 'cart'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.id', ondelete='CASCADE'), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    # relationship
    items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")

    def __repr__(self):
        return f"Cart(user_id={self.user_id})"


class CartItem(Base):
    """Savatdagi bitta mahsulot"""
    __tablename__ = 'cart_item'

    id = Column(Integer, primary_key=True)
    cart_id = Column(Integer, ForeignKey('cart.id', ondelete='CASCADE'), nullable=False)
    product_id = Column(Integer, ForeignKey('product.id', ondelete='CASCADE'), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    # relationship
    cart = relationship("Cart", back_populates="items")
    product = relationship("Product", back_populates="cart_items")

    def __repr__(self):
        return f"CartItem(product_id={self.product_id}, qty={self.quantity})"


class Order(Base):
    """Buyurtma"""
    __tablename__ = 'order'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    total_price = Column(Float, nullable=False, default=0.0)
    status = Column(SAEnum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    shipping_address = Column(String(500), nullable=True)
    phone = Column(String(30), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    # relationship
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"Order(id={self.id}, user_id={self.user_id}, status={self.status})"


class OrderItem(Base):
    """Buyurtmadagi bitta mahsulot - narx va miqdor buyurtma paytidagi holatini saqlaydi"""
    __tablename__ = 'order_item'

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('order.id', ondelete='CASCADE'), nullable=False)
    product_id = Column(Integer, ForeignKey('product.id', ondelete='SET NULL'), nullable=True)
    product_name = Column(String(150), nullable=False)   # snapshot
    price = Column(Float, nullable=False)                # buyurtma paytidagi narx
    quantity = Column(Integer, nullable=False)

    # relationship
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")

    @property
    def subtotal(self) -> float:
        return round(self.price * self.quantity, 2)

    def __repr__(self):
        return f"OrderItem(order_id={self.order_id}, product={self.product_name}, qty={self.quantity})"
