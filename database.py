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

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
