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

@app.route('/wishlist')
def wishlist():
    return render_template("Wishlist.html")

@app.route("/cart")
def cart():
    return render_template("CartPage.html")

if __name__ == "__main__":
    app.run(debug=True)
