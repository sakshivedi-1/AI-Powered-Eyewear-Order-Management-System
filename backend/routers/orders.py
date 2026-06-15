from fastapi import APIRouter, Request, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
import uuid
from database import get_db
from routers.auth import require_auth
from services.inventory_service import check_stock, deduct_stock

router = APIRouter()

SLA_HOURS = {
    'Single Vision': 72, 'Bifocal': 120, 'Progressive': 168,
    'High Index': 144, 'Photochromic': 120, 'Blue Light': 96
}

VALID_STATUSES = ['Order Placed','Stock Check','Lab Processing','QC','QC Failed - Reorder','Dispatch','Delivered']

@router.get("/")
def list_orders(
    status: Optional[str] = None,
    lens_type: Optional[str] = None,
    store: Optional[str] = None,
    priority: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    user = Depends(require_auth)
):
    sql = 'SELECT * FROM orders WHERE 1=1'
    params = []
    if status:
        sql += ' AND status = ?'
        params.append(status)
    if lens_type:
        sql += ' AND lens_type = ?'
        params.append(lens_type)
    if store:
        sql += ' AND store_location = ?'
        params.append(store)
    if priority:
        sql += ' AND priority = ?'
        params.append(priority)
    if search:
        sql += ' AND (customer_name LIKE ? OR id LIKE ? OR customer_phone LIKE ?)'
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        
    sql += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
    params.extend([limit, offset])
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(sql, tuple(params))
    orders = cursor.fetchall()
    cursor.execute('SELECT COUNT(*) FROM orders')
    total = cursor.fetchone()[0]
    conn.close()
    return {"orders": [dict(o) for o in orders], "total": total}

@router.get("/stats")
def get_stats(user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM orders")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM orders WHERE status NOT IN ('Delivered')")
    active = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM orders WHERE breach_probability = 100 AND status NOT IN ('Delivered')")
    breached = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM orders WHERE breach_probability >= 70 AND breach_probability < 100 AND status NOT IN ('Delivered')")
    atRisk = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM orders WHERE status = 'Delivered' AND date(delivered_at) = date('now')")
    deliveredToday = cursor.fetchone()[0]
    cursor.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status")
    byStatus = cursor.fetchall()
    conn.close()
    
    return {
        "total": total, "active": active, "breached": breached,
        "atRisk": atRisk, "deliveredToday": deliveredToday,
        "byStatus": [dict(s) for s in byStatus]
    }

@router.get("/{id}")
def get_order(id: str, user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (id,))
    order = cursor.fetchone()
    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")
    cursor.execute("SELECT * FROM status_logs WHERE order_id = ? ORDER BY created_at ASC", (id,))
    logs = cursor.fetchall()
    conn.close()
    return {"order": dict(order), "logs": [dict(l) for l in logs]}

class CreateOrderRequest(BaseModel):
    customer_name: str
    customer_phone: Optional[str] = None
    customer_email: Optional[str] = None
    store_location: str
    sph_right: Optional[float] = 0.0
    cyl_right: Optional[float] = 0.0
    axis_right: Optional[int] = 0
    add_right: Optional[float] = 0.0
    sph_left: Optional[float] = 0.0
    cyl_left: Optional[float] = 0.0
    axis_left: Optional[int] = 0
    add_left: Optional[float] = 0.0
    pd: Optional[float] = 64.0
    lens_type: str
    lens_index: str
    coating: Optional[str] = None
    frame_brand: Optional[str] = None
    frame_model: Optional[str] = None
    frame_color: Optional[str] = None
    priority: Optional[str] = 'normal'
    notes: Optional[str] = None
    total_amount: Optional[float] = 0.0

@router.post("/")
def create_order(req: CreateOrderRequest, request: Request, user = Depends(require_auth)):
    now_dt = datetime.utcnow()
    id = 'ORD-' + str(int(now_dt.timestamp() * 1000))[-6:]
    now = now_dt.isoformat() + "Z"
    sla_hours = SLA_HOURS.get(req.lens_type, 72)
    sla_deadline = (now_dt + timedelta(hours=sla_hours)).isoformat() + "Z"
    
    stockResult = check_stock(req.lens_type, req.lens_index, req.sph_right, req.cyl_right, req.coating)
    in_stock = 1 if stockResult else 0
    inventory_item_id = stockResult['id'] if stockResult else None
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO orders (id,customer_name,customer_phone,customer_email,store_location,sph_right,cyl_right,axis_right,add_right,sph_left,cyl_left,axis_left,add_left,pd,lens_type,lens_index,coating,frame_brand,frame_model,frame_color,status,sla_hours,breach_probability,in_stock,inventory_item_id,priority,notes,total_amount,created_at,updated_at,sla_deadline)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (id, req.customer_name, req.customer_phone, req.customer_email, req.store_location,
          req.sph_right, req.cyl_right, req.axis_right, req.add_right,
          req.sph_left, req.cyl_left, req.axis_left, req.add_left, req.pd,
          req.lens_type, req.lens_index, req.coating, req.frame_brand, req.frame_model, req.frame_color,
          'Order Placed', sla_hours, 0, in_stock, inventory_item_id,
          req.priority, req.notes, req.total_amount, now, now, sla_deadline))
          
    cursor.execute("INSERT INTO status_logs (order_id, old_status, new_status, changed_by, reason, created_at) VALUES (?,?,?,?,?,?)",
                   (id, None, 'Order Placed', user['username'], 'Order created', now))
                   
    conn.commit()
    conn.close()
    
    if in_stock and inventory_item_id:
        deduct_stock(inventory_item_id, 1)
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (id,))
    order = cursor.fetchone()
    conn.close()
    
    return {"order": dict(order), "in_stock": bool(in_stock), "stock_item": stockResult}

class UpdateStatusRequest(BaseModel):
    status: str
    reason: Optional[str] = None

@router.patch("/{id}/status")
def update_status(id: str, req: UpdateStatusRequest, request: Request, user = Depends(require_auth)):
    if req.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (id,))
    order = cursor.fetchone()
    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")
        
    now = datetime.utcnow().isoformat() + "Z"
    if req.status == 'Delivered':
        cursor.execute("UPDATE orders SET status = ?, updated_at = ?, delivered_at = ? WHERE id = ?", (req.status, now, now, id))
    else:
        cursor.execute("UPDATE orders SET status = ?, updated_at = ? WHERE id = ?", (req.status, now, id))
        
    cursor.execute("INSERT INTO status_logs (order_id, old_status, new_status, changed_by, reason, created_at) VALUES (?,?,?,?,?,?)",
                   (id, order['status'], req.status, user['username'], req.reason, now))
    conn.commit()
    conn.close()
    
    return {"success": True}
