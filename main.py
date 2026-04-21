from fastapi import FastAPI
from database import Base, engine
from users.models import User, TokenBlacklist
from orders.models import Product, Cart, CartItem, Order, OrderItem  # orders modellari
from users.router import router as user_router
from orders.router import router as order_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Shop", version="1.0.0")
app.include_router(router=user_router)
app.include_router(router=order_router)


@app.get('/')
def test():
    return {'message': True}
