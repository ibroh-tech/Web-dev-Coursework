from werkzeug.security import generate_password_hash
import database

# Admin credentials
username = "admin"
password = "admin123"  # Change this to your desired password

# Generate password hash
hashed_password = generate_password_hash(password)

# Get database connection
conn = database.get_db()
cursor = conn.cursor()

# Insert admin
try:
    cursor.execute(
        "INSERT INTO admins (username, password) VALUES (%s, %s)",
        (username, hashed_password)
    )
    conn.commit()
    print(f"✓ Admin '{username}' created successfully!")
except Exception as e:
    print(f"✗ Error: {e}")
finally:
    cursor.close()
    conn.close()