import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("DB_NAME")

def init_db():
    # 1️⃣ Connect to MySQL server (NO database yet)
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )
    cursor = conn.cursor()

    # 2️⃣ Create database
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")

    # 3️⃣ Select database
    cursor.execute(f"USE {DB_NAME}")

    # 4️⃣ Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            author VARCHAR(255) NOT NULL,
            description TEXT,
            price DECIMAL(10,2) NOT NULL,
            genre VARCHAR(100),
            stock INT DEFAULT 0,
            cover VARCHAR(255)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            first_name VARCHAR(100) NOT NULL,
            last_name VARCHAR(100) NOT NULL,
            email VARCHAR(255) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            address VARCHAR(255) NOT NULL,
            city VARCHAR(100) NOT NULL,
            postal_code VARCHAR(20) NOT NULL,
            country VARCHAR(100) NOT NULL,
            notes TEXT,
            payment_method VARCHAR(50) NOT NULL,
            subtotal DECIMAL(10, 2) NOT NULL,
            shipping DECIMAL(10, 2) NOT NULL,
            tax DECIMAL(10, 2) NOT NULL,
            total DECIMAL(10, 2) NOT NULL,
            status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled') DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_email (email),
            INDEX idx_status (status),
            INDEX idx_created_at (created_at)
        )
    """)

    # 8️⃣ Create order_items table with foreign keys
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id INT NOT NULL,
            book_id INT NOT NULL,
            title VARCHAR(255) NOT NULL,
            price DECIMAL(10, 2) NOT NULL,
            quantity INT NOT NULL,
            subtotal DECIMAL(10, 2) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (book_id) REFERENCES books(id),
            INDEX idx_order_id (order_id),
            INDEX idx_book_id (book_id)
        )
    """)



    conn.commit()
    cursor.close()
    conn.close()

def get_admin_by_username(username):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM admins WHERE username=%s", (username,))
    admin = cursor.fetchone()
    cursor.close()
    db.close()
    return admin


# ---------- Book queries ----------
def get_all_books():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM books ORDER BY id DESC")
    books = cursor.fetchall()

    cursor.close()
    conn.close()

    return books

def get_new_release_books(limit=4):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM books ORDER BY id DESC LIMIT %s", (limit,))
    books = cursor.fetchall()

    cursor.close()
    conn.close()

    return books

def insert_book(title, author, description, price, genre, stock, cover):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO books (title, author, description, price, genre, stock, cover)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (title, author, description, price, genre, stock, cover))
    db.commit()
    cursor.close()
    db.close()


def get_books_filtered(genre=None, search=None, sort_by='title_asc'):
    """Get books with optional filters and sorting"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    query = "SELECT * FROM books WHERE 1=1"
    params = []

    # Debug log initial query
    print(f"[DEBUG] Initial query: {query}")
    print(f"[DEBUG] Initial params: {params}")

    # Apply genre filter
    if genre:
        query += " AND genre = %s"
        params.append(genre)
        print(f"[DEBUG] After genre filter - Query: {query}")
        print(f"[DEBUG] Params after genre: {params}")

    # Apply search filter
    if search:
        query += " AND (title LIKE %s OR author LIKE %s OR genre LIKE %s)"
        search_param = f"%{search}%"
        params.extend([search_param, search_param, search_param])
        print(f"[DEBUG] After search filter - Query: {query}")
        print(f"[DEBUG] Search term: '{search}'")
        print(f"[DEBUG] Params after search: {params}")

    # Apply sorting
    if sort_by == 'title_asc':
        query += " ORDER BY title ASC"
    elif sort_by == 'title_desc':
        query += " ORDER BY title DESC"
    elif sort_by == 'price_asc':
        query += " ORDER BY price ASC"
    elif sort_by == 'price_desc':
        query += " ORDER BY price DESC"
    else:
        query += " ORDER BY id DESC"
    
    print(f"[DEBUG] Final query: {query}")
    print(f"[DEBUG] Final params: {params}")

    try:
        cursor.execute(query, params)
        books = cursor.fetchall()
        print(f"[DEBUG] Retrieved {len(books)} books from database")
    except Exception as e:
        print(f"[ERROR] Database query failed: {str(e)}")
        print(f"[ERROR] Query was: {query}")
        print(f"[ERROR] Params were: {params}")
        books = []
    finally:
        cursor.close()
        conn.close()

    return books


def get_book_by_id(book_id):
    """Get a single book by ID"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM books WHERE id = %s", (book_id,))
    book = cursor.fetchone()

    cursor.close()
    conn.close()

    return book


def get_random_book():
    """Get a single random book"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM books ORDER BY RAND() LIMIT 1")
    book = cursor.fetchone()

    cursor.close()
    conn.close()

    return book


def get_books_by_genre(genre, limit=4, exclude_id=None):
    """Get books by genre for related books section"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if exclude_id:
        cursor.execute(
            "SELECT * FROM books WHERE genre = %s AND id != %s LIMIT %s",
            (genre, exclude_id, limit)
        )
    else:
        cursor.execute(
            "SELECT * FROM books WHERE genre = %s LIMIT %s",
            (genre, limit)
        )

    books = cursor.fetchall()

    cursor.close()
    conn.close()

    return books


def get_all_genres():
    """Get list of all unique genres"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT DISTINCT genre FROM books WHERE genre IS NOT NULL ORDER BY genre")
    genres = cursor.fetchall()

    cursor.close()
    conn.close()

    return [g['genre'] for g in genres]


# Add these functions to your database.py

def create_order(first_name, last_name, email, phone, address, city, postal_code,
                 country, notes, payment_method, subtotal, shipping, tax, total, items):
    """Create a new order with order items"""
    conn = get_db()
    cursor = conn.cursor()

    try:
        # Insert order
        cursor.execute("""
                       INSERT INTO orders (first_name, last_name, email, phone, address, city,
                                           postal_code, country, notes, payment_method,
                                           subtotal, shipping, tax, total, status)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                       """, (
                           first_name, last_name, email, phone, address, city,
                           postal_code, country, notes, payment_method,
                           subtotal, shipping, tax, total, 'pending'
                       ))

        order_id = cursor.lastrowid

        # Insert order items
        for item in items:
            cursor.execute("""
                           INSERT INTO order_items (order_id, book_id, title, price, quantity, subtotal)
                           VALUES (%s, %s, %s, %s, %s, %s)
                           """, (
                               order_id, item['book_id'], item['title'],
                               item['price'], item['quantity'], item['subtotal']
                           ))

        conn.commit()
        return order_id

    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()


def get_order_by_id(order_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
    order = cursor.fetchone()

    if order:
        items_cursor = conn.cursor(dictionary=True)
        items_cursor.execute("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
        # ⚠️ Change 'items' to 'order_items' to avoid conflict!
        order['order_items'] = items_cursor.fetchall()
        items_cursor.close()

    cursor.close()
    conn.close()
    return order

def get_orders_by_email(email):
    """Get all orders for a specific email"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
                   SELECT *
                   FROM orders
                   WHERE email = %s
                   ORDER BY created_at DESC
                   """, (email,))

    orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return orders


def get_all_orders():
    """Get all orders (for admin)"""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
                   SELECT *
                   FROM orders
                   ORDER BY created_at DESC
                   """)

    orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return orders


def update_order_status(order_id, status):
    """Update order status"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
                   UPDATE orders
                   SET status     = %s,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = %s
                   """, (status, order_id))

    conn.commit()
    cursor.close()
    conn.close()


def update_book_stock(book_id, quantity):
    """Decrease book stock after purchase"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
                   UPDATE books
                   SET stock = stock - %s
                   WHERE id = %s
                     AND stock >= %s
                   """, (quantity, book_id, quantity))

    affected_rows = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()

    return affected_rows > 0

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
