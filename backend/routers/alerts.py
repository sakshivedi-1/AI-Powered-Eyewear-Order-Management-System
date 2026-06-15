from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from database import get_db
from routers.auth import require_auth
from services.alert_service import send_breach_alert

router = APIRouter()

@router.get("/")
def get_alerts(acknowledged: Optional[int] = Query(None), user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    
    sql = 'SELECT a.*, o.customer_name, o.lens_type, o.store_location FROM alerts a JOIN orders o ON a.order_id = o.id'
    params = []
    
    if acknowledged is not None:
        sql += ' WHERE a.acknowledged = ?'
        params.append(acknowledged)
        
    sql += ' ORDER BY a.created_at DESC LIMIT 50'
    cursor.execute(sql, tuple(params))
    alerts = cursor.fetchall()
    conn.close()
    
    return {"alerts": [dict(a) for a in alerts]}

@router.post("/{id}/acknowledge")
def acknowledge_alert(id: int, user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET acknowledged = 1, acknowledged_by = ?, acknowledged_at = CURRENT_TIMESTAMP WHERE id = ?", (user['username'], id))
    conn.commit()
    conn.close()
    return {"success": True}

class TestAlertRequest(BaseModel):
    order_id: str

@router.post("/send-test")
def send_test_alert(req: TestAlertRequest, user = Depends(require_auth)):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (req.order_id,))
    order = cursor.fetchone()
    conn.close()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    try:
        send_breach_alert(dict(order), order['breach_probability'])
        return {"success": True, "message": "Test alert sent"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
