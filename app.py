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
    new_release_books = database.get_new_release_books(limit=4)
    featured_book = database.get_random_book()
    return render_template(
        "Homepage.html",
        new_release_books=new_release_books,
        featured_book=featured_book,
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        next_url = request.args.get('next')
        if next_url:
            session['next_url'] = next_url
        return render_template('Login.html')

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
            session['logged_in'] = True

            next_url = request.form.get('next') or request.args.get('next') or session.pop('next_url', None)
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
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

from functools import wraps

def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('user_id'):
            flash('Please login to access this page', 'warning')
            session['next_url'] = request.full_path
            return redirect(url_for('login', next=request.full_path))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/check-user-email", methods=["POST"])
def check_user_email():
    """Check if a user with given email exists"""
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({"exists": False}), 400

    # Check if user exists in database
    user = database.get_user_by_email(email)

    return jsonify({"exists": user is not None})
@app.route("/books")
@login_required
def books():
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    sort_by = request.args.get('sort', 'title_asc')
    genre = request.args.get('genre', None)
    search = request.args.get('search', None)

    # Debug log the received parameters
    print(f"[DEBUG] Books route - Page: {page}, Sort: {sort_by}, Genre: {genre}, Search: '{search}'")

    # Get all books with optional filters
    all_books = database.get_books_filtered(genre=genre, search=search, sort_by=sort_by)

    # Debug log the number of books found
    print(f"[DEBUG] Found {len(all_books)} books matching the criteria")

    # Calculate pagination
    total_books = len(all_books)
    total_pages = max(1, math.ceil(total_books / BOOKS_PER_PAGE))  # Ensure at least 1 page

    # Ensure page is within valid range
    page = max(1, min(page, total_pages))

    # Get books for current page
    start_idx = (page - 1) * BOOKS_PER_PAGE
    end_idx = start_idx + BOOKS_PER_PAGE
    books = all_books[start_idx:end_idx]

    # Debug log pagination info
    print(f"[DEBUG] Showing books {start_idx + 1} to {min(end_idx, total_books)} of {total_books}")

    # Get all genres for filter
    genres = database.get_all_genres()

    return render_template(
        "books.html",
        books=books,
        total_books=total_books,
        current_page=page,
        total_pages=total_pages,
        sort_by=sort_by,
        search=search,
        selected_genre=genre,
        genres=genres
    )


@app.route("/book/<int:book_id>")
@login_required
def book_details(book_id):
    book = database.get_book_by_id(book_id)

    if not book:
        return "Book not found", 404

    # Get related books (same genre)
    related_books = database.get_books_by_genre(book['genre'], limit=4, exclude_id=book_id)

    return render_template("BookDetails.html", book=book, related_books=related_books)


@app.route("/add-to-cart", methods=["POST"])
@login_required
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

@app.route("/cart")
@login_required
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
@login_required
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
@login_required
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
@login_required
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


# Add these routes to your app.py

@app.route("/wishlist")
@login_required
def view_wishlist():
    """Display wishlist page with all wishlist items"""
    wishlist = session.get('wishlist', [])
    wishlist_items = []

    # Get book details for each item in wishlist
    for book_id in wishlist:
        book = database.get_book_by_id(int(book_id))
        if book:
            wishlist_items.append(book)

    return render_template("wishlist.html", wishlist_items=wishlist_items)


@app.route("/toggle-wishlist", methods=["POST"])
@login_required
def toggle_wishlist():
    """Add or remove book from wishlist"""
    data = request.get_json()
    book_id = str(data.get('book_id'))

    # Initialize wishlist in session if not exists
    if 'wishlist' not in session:
        session['wishlist'] = []

    wishlist = session['wishlist']

    # Toggle: remove if exists, add if doesn't exist
    if book_id in wishlist:
        wishlist.remove(book_id)
        status = 'removed'
    else:
        wishlist.append(book_id)
        status = 'added'

    session['wishlist'] = wishlist
    session.modified = True

    return jsonify({"status": status})


@app.route("/wishlist-count")
def wishlist_count():
    """Get number of items in wishlist"""
    wishlist = session.get('wishlist', [])
    return jsonify({"count": len(wishlist)})


@app.route("/wishlist-status")
def wishlist_status():
    """Check if a book is in wishlist"""
    book_id = str(request.args.get('book_id'))
    wishlist = session.get('wishlist', [])
    return jsonify({"in_wishlist": book_id in wishlist})


@app.route("/clear-wishlist", methods=["POST"])
@login_required
def clear_wishlist():
    """Clear all items from wishlist"""
    session['wishlist'] = []
    session.modified = True
    return jsonify({"status": "success"})


@app.route("/move-to-cart", methods=["POST"])
@login_required
def move_to_cart():
    """Move item from wishlist to cart"""
    data = request.get_json()
    book_id = str(data.get('book_id'))

    # Add to cart
    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']

    # Check if book exists and has stock
    book = database.get_book_by_id(int(book_id))
    if not book:
        return jsonify({"status": "error", "message": "Book not found"}), 404

    if book['stock'] < 1:
        return jsonify({"status": "error", "message": "Book is out of stock"}), 400

    # Add to cart
    if book_id in cart:
        cart[book_id] += 1
    else:
        cart[book_id] = 1

    # Remove from wishlist
    wishlist = session.get('wishlist', [])
    if book_id in wishlist:
        wishlist.remove(book_id)
        session['wishlist'] = wishlist

    session['cart'] = cart
    session.modified = True

    return jsonify({"status": "success", "message": "Moved to cart"})

@app.route("/faq")
def faq():
    return render_template("FAQpage.html")


# Add these routes to your app.py

@app.route("/checkout")
@login_required
def checkout():
    """Display checkout page with cart items"""
    cart = session.get('cart', {})

    # Check if cart is empty
    if not cart:
        return redirect(url_for('view_cart'))

    cart_items = []
    subtotal = 0

    # Get all cart items with book details
    for book_id, quantity in cart.items():
        book = database.get_book_by_id(int(book_id))
        if book:
            # Verify stock is still available
            if book['stock'] < quantity:
                flash(f"Sorry, only {book['stock']} copies of '{book['title']}' are available.", 'warning')
                # Update cart quantity to available stock
                cart[book_id] = book['stock']
                session['cart'] = cart
                session.modified = True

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
        "checkout.html",
        cart_items=cart_items,
        subtotal=subtotal,
        shipping=shipping,
        tax=tax,
        tax_rate=tax_rate,
        total=total
    )


@app.route("/place-order", methods=["POST"])
@login_required
def place_order():
    """Process order and save to database"""

    # Get cart
    cart = session.get('cart', {})
    if not cart:
        return jsonify({"status": "error", "message": "Cart is empty"}), 400

    # Get form data
    first_name = request.form.get('first_name')
    last_name = request.form.get('last_name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    address = request.form.get('address')
    city = request.form.get('city')
    postal_code = request.form.get('postal_code')
    country = request.form.get('country')
    notes = request.form.get('notes', '')
    payment_method = request.form.get('payment_method')

    # Validate required fields
    if not all([first_name, last_name, email, phone, address, city, postal_code, country, payment_method]):
        return jsonify({"status": "error", "message": "Please fill in all required fields"}), 400

    # Calculate totals
    cart_items = []
    subtotal = 0

    for book_id, quantity in cart.items():
        book = database.get_book_by_id(int(book_id))
        if book:
            # Check stock availability
            if book['stock'] < quantity:
                return jsonify({
                    "status": "error",
                    "message": f"Sorry, only {book['stock']} copies of '{book['title']}' are available."
                }), 400

            item_subtotal = float(book['price']) * quantity
            cart_items.append({
                'book_id': book['id'],
                'title': book['title'],
                'price': float(book['price']),
                'quantity': quantity,
                'subtotal': item_subtotal
            })
            subtotal += item_subtotal

    shipping = 0 if subtotal >= 100 else 10.00
    tax = subtotal * 0.10
    total = subtotal + shipping + tax

    try:
        # Create order in database
        order_id = database.create_order(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
            city=city,
            postal_code=postal_code,
            country=country,
            notes=notes,
            payment_method=payment_method,
            subtotal=subtotal,
            shipping=shipping,
            tax=tax,
            total=total,
            items=cart_items
        )

        # Update stock for each book
        for item in cart_items:
            database.update_book_stock(item['book_id'], item['quantity'])

        # Clear cart
        session['cart'] = {}
        session.modified = True

        # Return success with order ID
        return jsonify({
            "status": "success",
            "message": "Order placed successfully",
            "order_id": order_id,
            "redirect_url": url_for('order_success', order_id=order_id)
        })

    except Exception as e:
        print(f"Error placing order: {e}")
        return jsonify({"status": "error", "message": "Failed to place order. Please try again."}), 500


@app.route("/order-success/<int:order_id>")
def order_success(order_id):
    """Display order confirmation page"""
    order = database.get_order_by_id(order_id)

    if not order:
        return "Order not found", 404

    return render_template("OrderSuccess.html", order=order)


@app.route("/my-orders")
def my_orders():
    """Display user's order history (if email is tracked)"""
    # For now, this could be session-based or require login
    # You can implement user authentication later
    return render_template("my_orders.html")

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
