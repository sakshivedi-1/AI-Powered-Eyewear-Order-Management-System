from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from database import get_db
from routers.auth import require_auth

router = APIRouter()

@router.get("/")
def get_inventory(user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory ORDER BY lens_type, lens_index")
    rows = cursor.fetchall()
    conn.close()
    return {"inventory": [dict(row) for row in rows]}

class CheckStockRequest(BaseModel):
    lens_type: str
    lens_index: str
    sph: Optional[float] = 0.0
    cyl: Optional[float] = 0.0
    coating: str

@router.post("/check")
def check_stock_endpoint(req: CheckStockRequest, user = Depends(require_auth)):
    sph_val = float(req.sph) if req.sph else 0.0
    cyl_val = float(req.cyl) if req.cyl else 0.0
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM inventory
        WHERE lens_type = ? AND lens_index = ? AND coating = ?
        AND sph_from <= ? AND sph_to >= ?
        AND cyl_from <= ? AND cyl_to >= ?
        AND quantity > 0 LIMIT 1
    """, (req.lens_type, req.lens_index, req.coating, sph_val, sph_val, cyl_val, cyl_val))
    row = cursor.fetchone()
    conn.close()
    return {"in_stock": bool(row), "item": dict(row) if row else None}

class UpdateInventoryRequest(BaseModel):
    quantity: int
    reorder_threshold: Optional[int] = 5

@router.patch("/{id}")
def update_inventory(id: int, req: UpdateInventoryRequest, user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET quantity = ?, reorder_threshold = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (req.quantity, req.reorder_threshold, id))
    conn.commit()
    conn.close()
    return {"success": True}

class CreateInventoryRequest(BaseModel):
    lens_type: str
    lens_index: str
    sph_from: float
    sph_to: float
    cyl_from: float
    cyl_to: float
    coating: str
    quantity: Optional[int] = 0
    reorder_threshold: Optional[int] = 5
    unit_cost: Optional[float] = 0

@router.post("/")
def create_inventory(req: CreateInventoryRequest, user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO inventory (lens_type,lens_index,sph_from,sph_to,cyl_from,cyl_to,coating,quantity,reorder_threshold,unit_cost)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, (req.lens_type, req.lens_index, req.sph_from, req.sph_to, req.cyl_from, req.cyl_to, req.coating, req.quantity, req.reorder_threshold, req.unit_cost))
    conn.commit()
    item_id = cursor.lastrowid
    conn.close()
    return {"id": item_id}
