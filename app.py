from flask import Flask, render_template, url_for, request, redirect, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
import os
from dotenv import load_dotenv
import database
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

init_db()

@app.route("/")
def home():
    return render_template("index.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            return redirect(url_for('home'))

        flash("Invalid email or password", "danger")

    return render_template('Login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        hashed_password = generate_password_hash(password)

        try:
            conn = get_db()
            cursor = conn.cursor()

            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, hashed_password)
            )

            conn.commit()
            cursor.close()
            conn.close()

            flash("Account created successfully. Please login.", "success")
            return redirect(url_for('login'))

        except:
            flash("Email already exists!", "danger")

    return render_template('signup.html')

@app.route("/contact")
def contact():
    return render_template("ContactUs.html")

@app.route("/books")
def books():
    return render_template("books.html")

@app.route('/wishlist')
def wishlist():
    return render_template("Wishlist.html")

@app.route('/book-details')
def book_details():
    return render_template("BookDetails.html")

@app.route("/cart")
def cart():
    return render_template("CartPage.html")

@app.route("/faq")
def faq():
    return render_template("FAQpage.html")

@app.route("/checkout")
def checkout():
    return render_template("Checkout.html")

@app.route("/order-success-page")
def order_success_page():
    return render_template("OrderSuccess.html")

@app.route("/orders")
def orders():
    return render_template("Orders.html")


@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        # Return the login page HTML
        return render_template("admin_login.html")

    # POST request - handle login
    username = request.form["username"]
    password = request.form["password"]

    admin = database.get_admin_by_username(username)

    if admin and check_password_hash(admin["password"], password):
        session["admin_logged_in"] = True
        return redirect(url_for("admin_dashboard"))

    return {"status": "error", "message": "Invalid credentials"}, 401

# -------- Get books --------
@app.route("/admin-dashboard", methods=["GET"])
def admin_dashboard():
    if not session.get("admin_logged_in"):
        return redirect(url_for('admin_login'))

    books = database.get_all_books()

    # Debug
    print(f"Fetched {len(books)} books")

    return render_template("admin_dashboard.html", books=books)
@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for('admin_login'))

# -------- Add book --------
@app.route("/add-book", methods=["POST"])
def add_book():
    if not session.get("admin_logged_in"):
        return {"error": "Unauthorized"}, 401

    data = request.form
    cover_file = request.files.get("cover")
    cover_name = None

    if cover_file:
        os.makedirs("static/covers", exist_ok=True)
        cover_name = cover_file.filename
        cover_file.save(f"static/covers/{cover_name}")

    database.insert_book(
        title=data["title"],
        author=data["author"],
        description=data.get("description"),
        price=data["price"],
        genre=data.get("genre"),
        stock=data.get("stock", 0),
        cover=cover_name
    )

    return {"status": "success", "message": "Book added"}

if __name__ == "__main__":
    app.run(debug=True)
