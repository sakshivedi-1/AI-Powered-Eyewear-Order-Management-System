from database import get_db

def check_stock(lens_type, lens_index, sph, cyl, coating):
    sph_val = float(sph) if sph else 0.0
    cyl_val = float(cyl) if cyl else 0.0
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM inventory
        WHERE lens_type = ? AND lens_index = ? AND coating = ?
        AND sph_from <= ? AND sph_to >= ?
        AND cyl_from <= ? AND cyl_to >= ?
        AND quantity > 0 LIMIT 1
    """, (lens_type, lens_index, coating, sph_val, sph_val, cyl_val, cyl_val))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def deduct_stock(inventory_id, qty=1):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET quantity = MAX(0, quantity - ?), updated_at = CURRENT_TIMESTAMP WHERE id = ?", (qty, inventory_id))
    conn.commit()
    conn.close()
