from typing import List
from fastapi import APIRouter, HTTPException, Depends

from app.database import get_db
from app.schemas import OrderCreate, OrderOut, OrderStatusUpdate
from app.auth import get_current_user, require_admin

router = APIRouter()


def _get_order_with_items(db, order_id: int) -> dict:
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order = dict(order)
    items = db.execute(
        """SELECT oi.product_id, p.name as product_name, oi.quantity,
                  oi.unit_price, (oi.quantity * oi.unit_price) as subtotal
           FROM order_items oi JOIN products p ON oi.product_id = p.id
           WHERE oi.order_id = ?""",
        (order_id,),
    ).fetchall()
    order["items"] = [dict(i) for i in items]
    return order


@router.get("/", response_model=List[OrderOut])
def get_orders(current_user: dict = Depends(get_current_user)):
    """Get all orders for current user (admin sees all)."""
    with get_db() as db:
        if current_user["is_admin"]:
            rows = db.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
                (current_user["id"],),
            ).fetchall()
        orders = []
        for row in rows:
            o = dict(row)
            items = db.execute(
                """SELECT oi.product_id, p.name as product_name, oi.quantity,
                          oi.unit_price, (oi.quantity * oi.unit_price) as subtotal
                   FROM order_items oi JOIN products p ON oi.product_id = p.id
                   WHERE oi.order_id = ?""",
                (o["id"],),
            ).fetchall()
            o["items"] = [dict(i) for i in items]
            orders.append(o)
    return orders


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, current_user: dict = Depends(get_current_user)):
    """Get a specific order by ID."""
    with get_db() as db:
        order = _get_order_with_items(db, order_id)
    if not current_user["is_admin"] and order["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return order


@router.get("/status/{status}", response_model=List[OrderOut])
def get_orders_by_status(status: str, _: dict = Depends(require_admin)):
    """Get all orders by status (admin only)."""
    valid = {"pending", "confirmed", "shipped", "delivered", "cancelled"}
    if status not in valid:
        raise HTTPException(status_code=422, detail=f"Status must be one of {valid}")
    with get_db() as db:
        rows = db.execute("SELECT * FROM orders WHERE status = ?", (status,)).fetchall()
        orders = []
        for row in rows:
            o = dict(row)
            items = db.execute(
                """SELECT oi.product_id, p.name as product_name, oi.quantity,
                          oi.unit_price, (oi.quantity * oi.unit_price) as subtotal
                   FROM order_items oi JOIN products p ON oi.product_id = p.id
                   WHERE oi.order_id = ?""",
                (o["id"],),
            ).fetchall()
            o["items"] = [dict(i) for i in items]
            orders.append(o)
    return orders


@router.post("/", response_model=OrderOut, status_code=201)
def create_order(body: OrderCreate, current_user: dict = Depends(get_current_user)):
    """Place a new order."""
    if not body.items:
        raise HTTPException(status_code=422, detail="Order must have at least one item")
    with get_db() as db:
        total = 0.0
        validated_items = []
        for item in body.items:
            product = db.execute("SELECT * FROM products WHERE id = ?", (item.product_id,)).fetchone()
            if not product:
                raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
            if product["stock"] < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for product '{product['name']}' (available: {product['stock']})",
                )
            total += product["price"] * item.quantity
            validated_items.append((item, product))

        cur = db.execute(
            "INSERT INTO orders (user_id, total) VALUES (?, ?)",
            (current_user["id"], total),
        )
        order_id = cur.lastrowid

        for item, product in validated_items:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                (order_id, item.product_id, item.quantity, product["price"]),
            )
            db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (item.quantity, item.product_id),
            )

        order = _get_order_with_items(db, order_id)
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, current_user: dict = Depends(get_current_user)):
    """Cancel an order (owner or admin)."""
    with get_db() as db:
        order = _get_order_with_items(db, order_id)
        if not current_user["is_admin"] and order["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        if order["status"] not in ("pending", "confirmed"):
            raise HTTPException(status_code=400, detail="Only pending/confirmed orders can be cancelled")
        db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        # Restore stock
        for item in order["items"]:
            db.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (item["quantity"], item["product_id"]),
            )
        order = _get_order_with_items(db, order_id)
    return order


@router.put("/{order_id}/status", response_model=OrderOut)
def update_order_status(order_id: int, body: OrderStatusUpdate, _: dict = Depends(require_admin)):
    """Update order status (admin only)."""
    with get_db() as db:
        existing = db.execute("SELECT id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Order not found")
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (body.status, order_id))
        order = _get_order_with_items(db, order_id)
    return order


@router.delete("/{order_id}")
def delete_order(order_id: int, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Order not found")
        db.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    return {"message": "Order deleted"}
