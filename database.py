import sqlite3
from datetime import date

DB_NAME = "blessed_palace.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            unit TEXT,
            buying_price REAL,
            selling_price REAL,
            stock_quantity INTEGER DEFAULT 0,
            low_stock_threshold INTEGER DEFAULT 10
        );

        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            quantity INTEGER,
            unit_price REAL,
            total REAL,
            customer TEXT,
            date TEXT,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            type TEXT,
            quantity INTEGER,
            note TEXT,
            date TEXT,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
    """)

    # Seed sample Kenyan products only if table is empty
    existing = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]
    if existing == 0:
        sample_products = [
            ("Dasani Water 500ml", "Water", "crate", 250, 320, 50, 10),
            ("Aquafina Water 1L", "Water", "crate", 300, 380, 40, 10),
            ("Coca-Cola 500ml", "Soda", "crate", 600, 750, 30, 8),
            ("Fanta Orange 500ml", "Soda", "crate", 600, 750, 25, 8),
            ("Sprite 500ml", "Soda", "crate", 600, 750, 25, 8),
            ("Minute Maid Mango 1L", "Juice", "carton", 120, 160, 60, 15),
            ("Delmonte Pineapple 1L", "Juice", "carton", 140, 180, 45, 15),
            ("Keringet Water 1L", "Water", "crate", 280, 350, 35, 10),
        ]
        conn.executemany("""
            INSERT INTO products (name, category, unit, buying_price,
                                  selling_price, stock_quantity, low_stock_threshold)
            VALUES (?,?,?,?,?,?,?)
        """, sample_products)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("✅ Database initialized: blessed_palace.db")