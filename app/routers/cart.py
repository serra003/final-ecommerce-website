from typing import List
from fastapi import APIRouter, HTTPException, Depends

from app.database import get_db
from app.schemas import CartItemAdd, CartItemOut
from app.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=List[CartItemOut])
def get_cart(current_user: dict = Depends(get_current_user)):
    """Get current user's cart."""
    with get_db() as db:
        rows = db.execute(
            """SELECT ci.id, ci.product_id, p.name as product_name,
                      p.price, ci.quantity, (p.price * ci.quantity) as subtotal
               FROM cart_items ci JOIN products p ON ci.product_id = p.id
               WHERE ci.user_id = ?""",
            (current_user["id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/summary")
def get_cart_summary(current_user: dict = Depends(get_current_user)):
    """Get cart total and item count."""
    with get_db() as db:
        result = db.execute(
            """SELECT COUNT(*) as item_count, COALESCE(SUM(p.price * ci.quantity), 0) as total
               FROM cart_items ci JOIN products p ON ci.product_id = p.id
               WHERE ci.user_id = ?""",
            (current_user["id"],),
        ).fetchone()
    return {"item_count": result["item_count"], "total": result["total"]}


@router.post("/", response_model=CartItemOut, status_code=201)
def add_to_cart(body: CartItemAdd, current_user: dict = Depends(get_current_user)):
    """Add or update an item in the cart."""
    with get_db() as db:
        product = db.execute("SELECT * FROM products WHERE id = ?", (body.product_id,)).fetchone()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        if product["stock"] < body.quantity:
            raise HTTPException(status_code=400, detail="Insufficient stock")

        db.execute(
            """INSERT INTO cart_items (user_id, product_id, quantity)
               VALUES (?, ?, ?)
               ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + excluded.quantity""",
            (current_user["id"], body.product_id, body.quantity),
        )
        row = db.execute(
            """SELECT ci.id, ci.product_id, p.name as product_name,
                      p.price, ci.quantity, (p.price * ci.quantity) as subtotal
               FROM cart_items ci JOIN products p ON ci.product_id = p.id
               WHERE ci.user_id = ? AND ci.product_id = ?""",
            (current_user["id"], body.product_id),
        ).fetchone()
    return dict(row)


@router.delete("/{product_id}")
def remove_from_cart(product_id: int, current_user: dict = Depends(get_current_user)):
    """Remove an item from the cart."""
    with get_db() as db:
        existing = db.execute(
            "SELECT id FROM cart_items WHERE user_id = ? AND product_id = ?",
            (current_user["id"], product_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Item not in cart")
        db.execute(
            "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
            (current_user["id"], product_id),
        )
    return {"message": "Item removed from cart"}


@router.delete("/")
def clear_cart(current_user: dict = Depends(get_current_user)):
    """Clear the entire cart."""
    with get_db() as db:
        db.execute("DELETE FROM cart_items WHERE user_id = ?", (current_user["id"],))
    return {"message": "Cart cleared"}
