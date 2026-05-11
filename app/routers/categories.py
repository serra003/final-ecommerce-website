from typing import List
from fastapi import APIRouter, HTTPException, Depends

from app.database import get_db
from app.schemas import CategoryCreate, CategoryOut
from app.auth import require_admin

router = APIRouter()


@router.get("/", response_model=List[CategoryOut])
def get_categories():
    """List all categories."""
    with get_db() as db:
        rows = db.execute("SELECT * FROM categories").fetchall()
    return [dict(r) for r in rows]


@router.get("/{category_id}", response_model=CategoryOut)
def get_category(category_id: int):
    """Get a category by ID."""
    with get_db() as db:
        row = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")
    return dict(row)


@router.post("/", response_model=CategoryOut, status_code=201)
def create_category(body: CategoryCreate, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT id FROM categories WHERE name = ?", (body.name,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Category name already exists")
        cur = db.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (body.name, body.description),
        )
        row = db.execute("SELECT * FROM categories WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


@router.put("/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, body: CategoryCreate, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Category not found")
        db.execute(
            "UPDATE categories SET name = ?, description = ? WHERE id = ?",
            (body.name, body.description, category_id),
        )
        row = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    return dict(row)


@router.delete("/{category_id}")
def delete_category(category_id: int, _: dict = Depends(require_admin)):
    with get_db() as db:
        existing = db.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Category not found")
        db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    return {"message": "Category deleted"}
