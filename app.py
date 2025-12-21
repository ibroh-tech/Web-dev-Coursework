from flask import Flask, render_template, url_for, request, redirect, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
import os
from dotenv import load_dotenv
import database
load_dotenv()
import math

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

init_db()

BOOKS_PER_PAGE = 9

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
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    sort_by = request.args.get('sort', 'title_asc')
    genre = request.args.get('genre', None)
    search = request.args.get('search', None)

    # Get all books with optional filters
    all_books = database.get_books_filtered(genre=genre, search=search, sort_by=sort_by)

    # Calculate pagination
    total_books = len(all_books)
    total_pages = math.ceil(total_books / BOOKS_PER_PAGE)

    # Get books for current page
    start_idx = (page - 1) * BOOKS_PER_PAGE
    end_idx = start_idx + BOOKS_PER_PAGE
    books = all_books[start_idx:end_idx]

    # Get all genres for filter
    genres = database.get_all_genres()

    return render_template(
        "books.html",
        books=books,
        total_books=total_books,
        current_page=page,
        total_pages=total_pages,
        sort_by=sort_by,
        selected_genre=genre,
        genres=genres
    )


@app.route("/book/<int:book_id>")
def book_details(book_id):
    book = database.get_book_by_id(book_id)

    if not book:
        return "Book not found", 404

    # Get related books (same genre)
    related_books = database.get_books_by_genre(book['genre'], limit=4, exclude_id=book_id)

    return render_template("BookDetails.html", book=book, related_books=related_books)


@app.route("/add-to-cart", methods=["POST"])
def add_to_cart():
    data = request.get_json()
    book_id = data.get('book_id')

    # Initialize cart in session if not exists
    if 'cart' not in session:
        session['cart'] = {}

    # Add or increment book in cart
    cart = session['cart']
    book_id_str = str(book_id)

    if book_id_str in cart:
        cart[book_id_str] += 1
    else:
        cart[book_id_str] = 1

    session['cart'] = cart
    session.modified = True

    return jsonify({"status": "success", "message": "Book added to cart"})


# @app.route("/cart-count")
# def cart_count():
#     cart = session.get('cart', {})
#     count = sum(cart.values())
#     return jsonify({"count": count})
#

@app.route("/cart")
def view_cart():
    """Display shopping cart with calculations"""
    cart = session.get('cart', {})
    cart_items = []
    subtotal = 0

    # Get all cart items with book details
    for book_id, quantity in cart.items():
        book = database.get_book_by_id(int(book_id))
        if book:
            item_subtotal = float(book['price']) * quantity
            cart_items.append({
                'book': book,
                'quantity': quantity,
                'subtotal': item_subtotal
            })
            subtotal += item_subtotal

    # Calculate shipping (free shipping over $100, otherwise $10)
    shipping = 0 if subtotal >= 100 else 10.00

    # Calculate tax (10%)
    tax_rate = 0.10
    tax = subtotal * tax_rate

    # Calculate total
    total = subtotal + shipping + tax

    return render_template(
        "CartPage.html",
        cart_items=cart_items,
        subtotal=subtotal,
        shipping=shipping,
        tax=tax,
        tax_rate=tax_rate,
        total=total
    )


@app.route("/update-cart-quantity", methods=["POST"])
def update_cart_quantity():
    """Update quantity of item in cart"""
    data = request.get_json()
    book_id = str(data.get('book_id'))
    quantity = data.get('quantity', 1)

    if quantity < 1:
        return jsonify({"status": "error", "message": "Quantity must be at least 1"}), 400

    # Check stock
    book = database.get_book_by_id(int(book_id))
    if not book:
        return jsonify({"status": "error", "message": "Book not found"}), 404

    if quantity > book['stock']:
        return jsonify({"status": "error", "message": f"Only {book['stock']} items available"}), 400

    cart = session.get('cart', {})
    if book_id in cart:
        cart[book_id] = quantity
        session['cart'] = cart
        session.modified = True
        return jsonify({"status": "success"})

    return jsonify({"status": "error", "message": "Item not in cart"}), 404


@app.route("/remove-from-cart", methods=["POST"])
def remove_from_cart():
    """Remove item from cart"""
    data = request.get_json()
    book_id = str(data.get('book_id'))

    cart = session.get('cart', {})
    if book_id in cart:
        del cart[book_id]
        session['cart'] = cart
        session.modified = True
        return jsonify({"status": "success"})

    return jsonify({"status": "error", "message": "Item not in cart"}), 404


@app.route("/clear-cart", methods=["POST"])
def clear_cart():
    """Clear all items from cart"""
    session['cart'] = {}
    session.modified = True
    return jsonify({"status": "success"})


@app.route("/cart-count")
def cart_count():
    """Get total number of items in cart"""
    cart = session.get('cart', {})
    count = sum(cart.values())
    return jsonify({"count": count})


@app.route('/wishlist')
def wishlist():
    return render_template("Wishlist.html")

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
