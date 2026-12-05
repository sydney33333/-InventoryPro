
import os
import sqlite3
from psycopg.rows import tuple_row

# --------------------------------------------------
# PostgreSQL row support
# Allows both row["name"] and row[0] access
# --------------------------------------------------

class HybridRow(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


def hybrid_row_factory(cursor):

    def make_row(values):
        column_names = [column.name for column in cursor.description]
        return HybridRow(zip(column_names, values))

    return make_row


# --------------------------------------------------
# Database connection
# Local: SQLite
# Deployed: Neon PostgreSQL
# --------------------------------------------------
class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, params=None):
        query = query.replace("?", "%s")

        if params is None:
            return self.connection.execute(query)

        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


def get_db_connection():

    database_url = os.environ.get("DATABASE_URL")

    # Never allow production to fall back to temporary SQLite.
    if os.environ.get("VERCEL") and not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing. Configure Neon PostgreSQL "
            "in your Vercel environment variables."
        )

    if database_url:
        import psycopg

        connection = psycopg.connect(
            database_url,
            row_factory=hybrid_row_factory
        )

        return PostgresConnection(connection)

    # SQLite is only for local development.
    conn = sqlite3.connect("inventory.db")
    conn.row_factory = sqlite3.Row
    return conn




# --------------------------------------------------
# Database initialization
# --------------------------------------------------

def initialize_db():

    conn = get_db_connection()

    try:

        # ==========================================
        # POSTGRESQL / NEON
        # ==========================================

        if os.environ.get("DATABASE_URL"):

            # Suppliers
            conn.execute("""
                CREATE TABLE IF NOT EXISTS suppliers (
                    id SERIAL PRIMARY KEY,
                    supplier_name TEXT NOT NULL,
                    contact_person TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Products
            conn.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    sku TEXT UNIQUE NOT NULL,
                    category TEXT,
                    buying_price REAL NOT NULL,
                    selling_price REAL NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 0,
                    reorder_level INTEGER NOT NULL DEFAULT 5,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    supplier_id INTEGER REFERENCES suppliers(id)
                )
            """)

            # Add supplier_id to older databases if missing
            conn.execute("""
                ALTER TABLE products
                ADD COLUMN IF NOT EXISTS supplier_id INTEGER
                REFERENCES suppliers(id)
            """)

            # Stock movements
            conn.execute("""
                CREATE TABLE IF NOT EXISTS stock_movements (
                    id SERIAL PRIMARY KEY,
                    product_id INTEGER NOT NULL
                        REFERENCES products(id),
                    movement_type TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Categories
            conn.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE
                )
            """)

            # Import existing product categories
            conn.execute("""
                INSERT INTO categories (name)
                SELECT DISTINCT TRIM(category)
                FROM products
                WHERE category IS NOT NULL
                AND TRIM(category) != ''
                ON CONFLICT (name) DO NOTHING
            """)

            # Business settings
            conn.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    business_name TEXT NOT NULL DEFAULT 'My Business',
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    currency TEXT NOT NULL DEFAULT 'KSh'
                )
            """)

            conn.execute("""
                INSERT INTO settings (id)
                VALUES (1)
                ON CONFLICT (id) DO NOTHING
            """)

        # ==========================================
        # SQLITE / LOCAL DEVELOPMENT
        # ==========================================

        else:

            # Suppliers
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

            # Products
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

            # Stock movements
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

            # Categories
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

            # Business settings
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

            # Add supplier_id to existing products table if missing
            product_columns = conn.execute(
                "PRAGMA table_info(products)"
            ).fetchall()

            if "supplier_id" not in [
                column["name"] for column in product_columns
            ]:
                conn.execute("""
                    ALTER TABLE products
                    ADD COLUMN supplier_id INTEGER
                    REFERENCES suppliers(id)
                """)

            # Create default settings
            conn.execute("""
                INSERT OR IGNORE INTO settings (id)
                VALUES (1)
            """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
