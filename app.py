from flask import Flask, render_template, url_for, request, redirect, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
import os
from dotenv import load_dotenv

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

if __name__ == "__main__":
    app.run(debug=True)
