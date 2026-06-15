import sqlite3
import os
import bcrypt
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

DB_PATH = os.environ.get('DB_PATH', os.path.join(DATA_DIR, 'oms.db'))

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'staff',
            email TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            customer_name TEXT NOT NULL,
            customer_phone TEXT,
            customer_email TEXT,
            store_location TEXT NOT NULL,
            sph_right REAL, cyl_right REAL, axis_right INTEGER, add_right REAL,
            sph_left REAL, cyl_left REAL, axis_left INTEGER, add_left REAL,
            pd REAL,
            lens_type TEXT NOT NULL,
            lens_index TEXT NOT NULL,
            coating TEXT,
            frame_brand TEXT,
            frame_model TEXT,
            frame_color TEXT,
            status TEXT DEFAULT 'Order Placed',
            sla_hours INTEGER NOT NULL,
            breach_probability INTEGER DEFAULT 0,
            in_stock INTEGER DEFAULT 0,
            inventory_item_id INTEGER,
            priority TEXT DEFAULT 'normal',
            notes TEXT,
            total_amount REAL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            sla_deadline DATETIME,
            delivered_at DATETIME
        );

        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lens_type TEXT NOT NULL,
            lens_index TEXT NOT NULL,
            sph_from REAL NOT NULL,
            sph_to REAL NOT NULL,
            cyl_from REAL NOT NULL,
            cyl_to REAL NOT NULL,
            coating TEXT NOT NULL,
            quantity INTEGER DEFAULT 0,
            reorder_threshold INTEGER DEFAULT 5,
            unit_cost REAL,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS status_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            changed_by TEXT NOT NULL,
            reason TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            breach_probability INTEGER,
            email_sent INTEGER DEFAULT 0,
            email_recipient TEXT,
            acknowledged INTEGER DEFAULT 0,
            acknowledged_by TEXT,
            acknowledged_at DATETIME,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)

    seed_data(conn)
    conn.commit()
    conn.close()
    print('[DB] Database initialized')

def seed_data(conn):
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users')
    user_count = cursor.fetchone()[0]
    if user_count > 0:
        return

    # Seed users
    def hash_pw(pw):
        return bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    users = [
        ('admin', hash_pw('admin123'), 'Admin User', 'admin', 'admin@eyewear.com'),
        ('manager', hash_pw('manager123'), 'Store Manager', 'manager', 'manager@eyewear.com'),
        ('staff', hash_pw('staff123'), 'Lab Staff', 'staff', 'staff@eyewear.com')
    ]
    cursor.executemany("INSERT INTO users (username, password_hash, full_name, role, email) VALUES (?,?,?,?,?)", users)

    # Seed inventory
    inventory = [
        ('Single Vision', '1.5', -6.0, 0, -2.0, 0, 'Anti-Reflective', 45, 10, 250),
        ('Single Vision', '1.5', 0, 4.0, -2.0, 0, 'Anti-Reflective', 30, 10, 250),
        ('Single Vision', '1.56', -6.0, 0, -2.0, 0, 'Blue Cut', 38, 8, 350),
        ('Single Vision', '1.56', 0, 4.0, -2.0, 0, 'Blue Cut', 22, 8, 350),
        ('Single Vision', '1.61', -8.0, 0, -4.0, 0, 'Anti-Reflective', 20, 5, 500),
        ('Single Vision', '1.67', -10.0, 0, -4.0, 0, 'Multi-Coat', 12, 5, 750),
        ('Bifocal', '1.5', -4.0, 0, -2.0, 0, 'Anti-Reflective', 18, 5, 450),
        ('Bifocal', '1.56', -4.0, 0, -2.0, 0, 'UV Protection', 15, 5, 550),
        ('Progressive', '1.56', -4.0, 0, -2.0, 0, 'Anti-Reflective', 10, 4, 900),
        ('Progressive', '1.61', -6.0, 0, -2.0, 0, 'Multi-Coat', 8, 4, 1200),
        ('Photochromic', '1.5', -4.0, 0, -2.0, 0, 'UV Protection', 14, 5, 650),
        ('Photochromic', '1.56', -6.0, 0, -2.0, 0, 'UV Protection', 9, 4, 800),
        ('Blue Light', '1.56', -4.0, 4.0, -2.0, 0, 'Blue Cut', 3, 8, 400),
        ('High Index', '1.67', -10.0, 0, -4.0, 0, 'Multi-Coat', 7, 3, 1100),
        ('High Index', '1.74', -12.0, 0, -4.0, 0, 'Multi-Coat', 4, 3, 1500),
    ]
    cursor.executemany("INSERT INTO inventory (lens_type, lens_index, sph_from, sph_to, cyl_from, cyl_to, coating, quantity, reorder_threshold, unit_cost) VALUES (?,?,?,?,?,?,?,?,?,?)", inventory)

    # Seed orders
    now = datetime.utcnow()
    def h(n): return (now - timedelta(hours=n)).isoformat() + "Z"
    def hs(n): return (now + timedelta(hours=n)).isoformat() + "Z"

    orders = [
        ('ORD-001','Rahul Sharma','9876543210','rahul@email.com','Mumbai Central',-2.5,-0.75,90,0,-3.0,-1.0,85,0,64,'Single Vision','1.56','Blue Cut','Ray-Ban','RB3025','Black','Delivered',72,0,1,'normal',3200,h(80),h(2),hs(0)),
        ('ORD-002','Priya Menon','9876543211','priya@email.com','Delhi Connaught',-1.5,-0.5,180,2.0,-1.5,-0.5,180,2.0,62,'Progressive','1.61','Multi-Coat','Titan','T1234','Tortoise','Delivered',168,0,0,'normal',8500,h(200),h(10),hs(0)),
        ('ORD-003','Amit Patel','9876543212','amit@email.com','Bangalore Koramangala',-4.0,-1.25,95,0,-3.75,-1.0,90,0,66,'High Index','1.67','Multi-Coat','Oakley','OX1234','Silver','Delivered',144,0,0,'vip',9800,h(160),h(5),hs(0)),
        ('ORD-004','Sneha Reddy','9876543213','sneha@email.com','Chennai Anna Nagar',0,0,0,2.5,0,0,0,2.5,60,'Bifocal','1.5','Anti-Reflective','Fastrack','F567','Blue','Delivered',120,0,1,'normal',4500,h(130),h(3),hs(0)),
        ('ORD-005','Vikas Kumar','9876543214','vikas@email.com','Pune FC Road',-6.0,-2.0,110,0,-5.75,-1.75,105,0,68,'High Index','1.74','Multi-Coat','Gucci','GG0001','Gold','Delivered',144,0,0,'vip',15000,h(170),h(8),hs(0)),
        ('ORD-006','Anita Singh','9876543215','anita@email.com','Mumbai Central',-2.0,-0.5,180,0,-2.25,-0.75,175,0,63,'Single Vision','1.56','Blue Cut','Vogue','VO5678','Pink','Dispatch',72,5,1,'normal',2800,h(60),h(1),hs(15)),
        ('ORD-007','Rohan Gupta','9876543216','rohan@email.com','Delhi Connaught',-3.5,-1.0,85,0,-3.25,-0.75,80,0,65,'Photochromic','1.56','UV Protection','Titan','T5678','Brown',  'Dispatch',120,5,0,'normal',5200,h(100),h(2),hs(22)),
        ('ORD-008','Deepika Nair','9876543217','deepika@email.com','Bangalore Koramangala',0,0,0,1.5,0,0,0,2.0,61,'Bifocal','1.5','Anti-Reflective','Lenskart','LK234','Black','Dispatch',120,8,1,'normal',3900,h(90),h(1),hs(30)),
        ('ORD-009','Suresh Iyer','9876543218','suresh@email.com','Chennai Anna Nagar',-1.0,-0.25,170,0,-0.75,0,0,0,62,'Blue Light','1.56','Blue Cut','Rayban','RB7047','Matte Black','Dispatch',96,10,1,'normal',3500,h(75),h(2),hs(20)),
        ('ORD-010','Kavya Joshi','9876543219','kavya@email.com','Pune FC Road',-5.0,-1.5,100,0,-4.75,-1.25,95,0,64,'High Index','1.67','Multi-Coat','Prada','PR01MV','Havana','Dispatch',144,8,0,'urgent',12000,h(120),h(3),hs(24)),
        ('ORD-011','Arjun Mehta','9876543220','arjun@email.com','Mumbai Central',-2.75,-0.5,90,2.5,-3.0,-0.75,85,2.5,63,'Progressive','1.61','Multi-Coat','Titan','T9012','Gunmetal','QC',168,45,0,'normal',7800,h(130),h(4),hs(36)),
        ('ORD-012','Lalitha Rao','9876543221','lalitha@email.com','Delhi Connaught',-1.25,-0.25,180,0,-1.5,-0.5,175,0,61,'Single Vision','1.5','Anti-Reflective','Fastrack','F890','Red','QC',72,65,1,'normal',2200,h(55),h(1),hs(17)),
        ('ORD-013','Nikhil Shetty','9876543222','nikhil@email.com','Bangalore Koramangala',-4.5,-1.75,95,0,-4.25,-1.5,90,0,67,'High Index','1.67','Multi-Coat','Oakley','OX5678','Black','QC',144,72,0,'urgent',10500,h(115),h(3),hs(28)),
        ('ORD-014','Meera Pillai','9876543223','meera@email.com','Chennai Anna Nagar',0,0,0,2.0,0,0,0,2.0,60,'Bifocal','1.56','UV Protection','Lenskart','LK567','Rose Gold','QC',120,55,0,'normal',4800,h(95),h(2),hs(25)),
        ('ORD-015','Karan Bhat','9876543224','karan@email.com','Pune FC Road',-3.0,-1.0,85,0,-3.25,-1.25,90,0,65,'Photochromic','1.56','UV Protection','Ray-Ban','RB3447','Silver','QC',120,60,0,'normal',5500,h(100),h(3),hs(20)),
        ('ORD-016','Divya Srinivas','9876543225','divya@email.com','Mumbai Central',-7.0,-2.5,105,0,-6.75,-2.25,100,0,66,'High Index','1.74','Multi-Coat','Gucci','GG0002','Black','QC Failed - Reorder',144,95,0,'urgent',16000,h(128),h(0),hs(15)),
        ('ORD-017','Sanjay Patil','9876543226','sanjay@email.com','Delhi Connaught',-2.0,-0.75,90,0,-2.25,-1.0,85,0,64,'Single Vision','1.61','Anti-Reflective','Titan','T3456','Blue','QC Failed - Reorder',96,88,0,'normal',4200,h(82),h(0),hs(12)),
        ('ORD-018','Asha Krishnan','9876543227','asha@email.com','Bangalore Koramangala',0,0,0,3.0,0,0,0,3.0,62,'Progressive','1.56','Multi-Coat','Vogue','VO1234','Brown','Lab Processing',168,75,0,'urgent',8200,h(120),h(6),hs(48)),
        ('ORD-019','Ravi Nambiar','9876543228','ravi@email.com','Chennai Anna Nagar',-3.5,-1.25,95,0,-3.75,-1.5,90,0,65,'Photochromic','1.5','UV Protection','Fastrack','F234','Black','Lab Processing',120,68,0,'normal',4900,h(90),h(4),hs(30)),
        ('ORD-020','Pooja Desai','9876543229','pooja@email.com','Pune FC Road',-1.0,-0.25,180,1.5,-0.75,0,0,2.0,61,'Progressive','1.67','Multi-Coat','Titan','T7890','Purple','Lab Processing',168,55,0,'normal',9200,h(100),h(5),hs(68)),
        ('ORD-021','Manish Agarwal','9876543230','manish@email.com','Mumbai Central',-5.5,-2.0,100,0,-5.25,-1.75,95,0,67,'High Index','1.67','Multi-Coat','Ray-Ban','RB5154','Tortoise','Lab Processing',144,80,0,'vip',11000,h(128),h(3),hs(16)),
        ('ORD-022','Sunita Verma','9876543231','sunita@email.com','Delhi Connaught',-1.5,-0.5,180,0,-1.75,-0.75,175,0,62,'Single Vision','1.56','Blue Cut','Fastrack','F678','White','Lab Processing',72,82,1,'normal',2600,h(63),h(2),hs(9)),
        ('ORD-023','Aditya Mishra','9876543232','aditya@email.com','Bangalore Koramangala',-2.5,-0.75,85,0,-2.75,-1.0,80,0,64,'Blue Light','1.56','Blue Cut','Lenskart','LK890','Black','Stock Check',96,20,0,'normal',3300,h(10),h(0),hs(86)),
        ('ORD-024','Rekha Nair','9876543233','rekha@email.com','Chennai Anna Nagar',0,0,0,1.75,0,0,0,2.25,60,'Bifocal','1.5','Anti-Reflective','Vogue','VO2345','Gold','Stock Check',120,15,1,'normal',4100,h(8),h(0),hs(112)),
        ('ORD-025','Vijay Chakraborty','9876543234','vijay@email.com','Pune FC Road',-4.0,-1.5,90,0,-3.75,-1.25,85,0,66,'Photochromic','1.56','UV Protection','Oakley','OX2345','Matte Black','Stock Check',120,18,0,'normal',5800,h(6),h(0),hs(114)),
        ('ORD-026','Nisha Kulkarni','9876543235','nisha@email.com','Mumbai Central',-9.0,-3.0,110,0,-8.5,-2.75,105,0,65,'High Index','1.74','Multi-Coat','Gucci','GG0003','Burgundy','Order Placed',144,5,0,'urgent',18000,h(2),h(0),hs(142)),
        ('ORD-027','Tarun Bose','9876543236','tarun@email.com','Delhi Connaught',-1.0,0,0,0,-0.75,-0.25,170,0,63,'Single Vision','1.5','Anti-Reflective','Fastrack','F901','Navy','Order Placed',72,2,1,'normal',1900,h(1),h(0),hs(71)),
        ('ORD-028','Geetha Subramaniam','9876543237','geetha@email.com','Bangalore Koramangala',0,0,0,2.25,0,0,0,2.25,61,'Progressive','1.61','Multi-Coat','Titan','T5678','Silver','Lab Processing',168,90,0,'urgent',8800,h(155),h(4),hs(13)),
        ('ORD-029','Ashok Pillai','9876543238','ashok@email.com','Chennai Anna Nagar',-3.0,-1.0,90,2.0,-3.25,-1.25,85,2.0,64,'Bifocal','1.56','UV Protection','Lenskart','LK123','Black','QC',120,85,0,'urgent',5600,h(108),h(2),hs(12)),
        ('ORD-030','Ananya Roy','9876543239','ananya@email.com','Pune FC Road',-2.0,-0.5,175,0,-1.75,-0.25,180,0,62,'Single Vision','1.56','Blue Cut','Ray-Ban','RB3016','Havana','Lab Processing',72,92,0,'urgent',3800,h(68),h(1),hs(4)),
    ]

    for o in orders:
        cursor.execute("INSERT INTO orders (id,customer_name,customer_phone,customer_email,store_location,sph_right,cyl_right,axis_right,add_right,sph_left,cyl_left,axis_left,add_left,pd,lens_type,lens_index,coating,frame_brand,frame_model,frame_color,status,sla_hours,breach_probability,in_stock,priority,total_amount,created_at,updated_at,sla_deadline) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", o)
        cursor.execute("INSERT INTO status_logs (order_id, old_status, new_status, changed_by, reason, created_at) VALUES (?,?,?,?,?,?)", (o[0], None, 'Order Placed', 'system', 'Order created', o[26]))
        if o[20] != 'Order Placed':
            t_created = datetime.fromisoformat(o[26].replace("Z", "+00:00")).replace(tzinfo=None)
            t_updated = (t_created + timedelta(minutes=30)).isoformat() + "Z"
            cursor.execute("INSERT INTO status_logs (order_id, old_status, new_status, changed_by, reason, created_at) VALUES (?,?,?,?,?,?)", (o[0], 'Order Placed', 'Stock Check', 'system', None, t_updated))

    cursor.execute("UPDATE orders SET delivered_at = updated_at WHERE status = 'Delivered'")

    alerts = [
        ('ORD-016','breach_risk','Order ORD-016 (Divya Srinivas) is at 95% breach probability. Status: QC Failed - Reorder.',95, h(2)),
        ('ORD-030','breach_risk','Order ORD-030 (Ananya Roy) is at 92% breach probability — only 4 hours remaining.',92, h(1)),
        ('ORD-028','breach_risk','Order ORD-028 (Geetha Subramaniam) is at 90% breach probability. Still in Lab Processing.',90, h(3)),
        ('ORD-022','breach_risk','Order ORD-022 (Sunita Verma) is at 82% breach probability. SLA expires in ~9 hours.',82, h(1))
    ]
    cursor.executemany("INSERT INTO alerts (order_id, alert_type, message, breach_probability, created_at) VALUES (?,?,?,?,?)", alerts)

    print('[DB] Seed data inserted: 3 users, 15 inventory rows, 30 orders')
