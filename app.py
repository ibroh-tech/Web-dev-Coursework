from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login")
def login():
    return render_template("Login.html")

@app.route("/signup")
def signup():
    return render_template("Signup.html")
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
