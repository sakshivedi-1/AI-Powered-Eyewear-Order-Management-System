from datetime import datetime
import os
from database import get_db
from services.alert_service import send_breach_alert

STAGE_WEIGHTS = {
    'Order Placed': 0.2,
    'Stock Check': 0.4,
    'Lab Processing': 0.9,
    'QC': 0.7,
    'QC Failed - Reorder': 1.5,
    'Dispatch': 0.1,
    'Delivered': 0
}

def calculate_breach_probability(order):
    if order['status'] == 'Delivered': return 0
    if order['status'] == 'Dispatch': return 5
    
    now = datetime.utcnow()
    created = datetime.fromisoformat(order['created_at'].replace("Z", "+00:00")).replace(tzinfo=None)
    deadline = datetime.fromisoformat(order['sla_deadline'].replace("Z", "+00:00")).replace(tzinfo=None)
    
    if now >= deadline: return 100
    
    total_ms = (deadline - created).total_seconds() * 1000
    elapsed_ms = (now - created).total_seconds() * 1000
    time_used_pct = (elapsed_ms / total_ms) * 100 if total_ms > 0 else 100
    stage_weight = STAGE_WEIGHTS.get(order['status'], 0.5)
    
    prob = time_used_pct * stage_weight
    if order['status'] == 'QC Failed - Reorder':
        prob = max(prob, 75)
    if time_used_pct > 80 and order['status'] in ['Lab Processing', 'QC']:
        prob = max(prob, 85)
        
    return min(99, round(prob))

def run_prediction_engine():
    print("[Prediction] Running TAT prediction engine...")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE status NOT IN ('Delivered')")
    active_orders = cursor.fetchall()
    alerts_sent = 0
    
    for row in active_orders:
        order = dict(row)
        prob = calculate_breach_probability(order)
        cursor.execute("UPDATE orders SET breach_probability = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (prob, order['id']))
        
        if prob >= 70:
            cursor.execute("""
                SELECT id FROM alerts WHERE order_id = ? AND alert_type = 'breach_risk'
                AND created_at > datetime('now', '-2 hours')
            """, (order['id'],))
            recent_alert = cursor.fetchone()
            
            if not recent_alert:
                msg = f"⚠️ SLA Breach Risk: Order {order['id']} ({order['customer_name']}) — {prob}% breach probability. Status: {order['status']}. Lens: {order['lens_type']}. Store: {order['store_location']}."
                cursor.execute("INSERT INTO alerts (order_id, alert_type, message, breach_probability) VALUES (?,?,?,?)", (order['id'], 'breach_risk', msg, prob))
                order['breach_probability'] = prob
                
                try:
                    send_breach_alert(order, prob)
                    email_to = os.environ.get('EMAIL_TO', '')
                    cursor.execute("UPDATE alerts SET email_sent = 1, email_recipient = ? WHERE order_id = ? AND alert_type = 'breach_risk' ORDER BY id DESC LIMIT 1", (email_to, order['id']))
                    alerts_sent += 1
                except Exception as e:
                    print(f"[Prediction] Email alert failed for {order['id']}: {e}")
                    
    conn.commit()
    conn.close()
    print(f"[Prediction] Updated {len(active_orders)} orders. Alerts sent: {alerts_sent}")
