from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import auth, products, orders, cart, categories

app = FastAPI(
    title="E-Commerce API",
    description="Full-featured e-commerce REST API built with FastAPI",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(products.router, prefix="/products", tags=["Products"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])
app.include_router(cart.router, prefix="/cart", tags=["Cart"])
app.include_router(categories.router, prefix="/categories", tags=["Categories"])

@app.get("/", tags=["Root"])
def root():
    return {"message": "E-Commerce API is running", "docs": "/docs"}
