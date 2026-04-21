from database import Base, engine
from users.models import User, TokenBlacklist
from orders.models import Product, Cart, CartItem, Order, OrderItem

Base.metadata.create_all(bind=engine)
print("Barcha jadvallar yaratildi!")
