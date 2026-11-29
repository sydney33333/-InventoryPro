
import sqlite3

def get_db_connection():
    conn = sqlite3.connect("inventory.db")
    conn.row_factory = sqlite3.Row
    return conn

def initialize_db():
    conn = get_db_connection()

   
    # Products table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sku TEXT UNIQUE NOT NULL,
            category TEXT,
            buying_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            reorder_level INTEGER NOT NULL DEFAULT 5,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            supplier_id INTEGER,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        )
    """)


    # Stock movements table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    # Categories table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    # Import existing product categories
    conn.execute("""
        INSERT OR IGNORE INTO categories (name)
        SELECT DISTINCT TRIM(category)
        FROM products
        WHERE category IS NOT NULL
        AND TRIM(category) != ''
    """)
  
    # Business settings table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            business_name TEXT NOT NULL DEFAULT 'My Business',
            phone TEXT,
            email TEXT,
            address TEXT,
            currency TEXT NOT NULL DEFAULT 'KSh'
        )
    """)

    # Suppliers table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            supplier_name TEXT NOT NULL,
            contact_person TEXT,
            phone TEXT,
            email TEXT,
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
        # Add supplier_id to existing products table if missing
    product_columns = conn.execute(
        "PRAGMA table_info(products)"
    ).fetchall()

    if "supplier_id" not in [column["name"] for column in product_columns]:
        conn.execute("""
            ALTER TABLE products
            ADD COLUMN supplier_id INTEGER REFERENCES suppliers(id)
        """)

    # Create default settings if they do not exist
    conn.execute("""
        INSERT OR IGNORE INTO settings (id)
        VALUES (1)
    """)

    conn.commit()
    conn.close()
