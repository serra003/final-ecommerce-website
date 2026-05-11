from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query

from app.database import get_db
from app.schemas import ProductCreate, ProductUpdate, ProductOut
from app.auth import get_current_user, require_admin
router = APIRouter()


@router.get("/", response_model=List[ProductOut])
def get_products(
    category_id: Optional[int] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    in_stock: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List products with optional filtering and pagination."""
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    if category_id:
        query += " AND category_id = ?"
        params.append(category_id)
    if min_price is not None:
        query += " AND price >= ?"
        params.append(min_price)
    if max_price is not None:
        query += " AND price <= ?"
        params.append(max_price)
    if in_stock:
        query += " AND stock > 0"
    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, skip])

    with get_db() as db:
        rows = db.execute(query, params).fetchall()
    return [dict(r) for r in rows]


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int):
    """Get a single product by ID."""
    with get_db() as db:
        row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@router.get("/category/{category_id}", response_model=List[ProductOut])
def get_products_by_category(category_id: int):
    """Get all products in a category."""
    with get_db() as db:
        rows = db.execute("SELECT * FROM products WHERE category_id = ?", (category_id,)).fetchall()
    return [dict(r) for r in rows]


@router.post("/", response_model=ProductOut, status_code=201)
def create_product(body: ProductCreate, _: dict = Depends(require_admin)):
    with get_db() as db:
        if body.category_id:
            cat = db.execute("SELECT id FROM categories WHERE id = ?", (body.category_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=404, detail="Category not found")
        cur = db.execute(
            "INSERT INTO products (name, description, price, stock, category_id) VALUES (?, ?, ?, ?, ?)",
            (body.name, body.description, body.price, body.stock, body.category_id),
        )
        row = db.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, body: ProductUpdate, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
        updated = dict(existing)
        if body.name is not None:
            updated["name"] = body.name
        if body.description is not None:
            updated["description"] = body.description
        if body.price is not None:
            if body.price <= 0:
                raise HTTPException(status_code=422, detail="Price must be positive")
            updated["price"] = body.price
        if body.stock is not None:
            if body.stock < 0:
                raise HTTPException(status_code=422, detail="Stock cannot be negative")
            updated["stock"] = body.stock
        if body.category_id is not None:
            updated["category_id"] = body.category_id
        db.execute(
            "UPDATE products SET name=?, description=?, price=?, stock=?, category_id=? WHERE id=?",
            (updated["name"], updated["description"], updated["price"], updated["stock"], updated["category_id"], product_id),
        )
        row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row)


@router.delete("/{product_id}")
def delete_product(product_id: int, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    return {"message": "Product deleted"}
