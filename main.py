import sqlite3
from datetime import datetime

from flask import Flask, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "dev-secret-change-this"
DATABASE = "listings.db"

# account that can post listings
OWNER_USERNAME = 'da'
OWNER_PASSWORD_HASH = generate_password_hash('owner123')

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                location TEXT NOT NULL,
                price INTEGER NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.commit()


def login_required(view):
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@app.route("/")
def index():
    db = get_db()
    listings = db.execute(
        "SELECT * FROM listings ORDER BY created_at DESC"
    ).fetchall()
    return render_template("index.html", listings=listings)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if username == OWNER_USERNAME and check_password_hash(
            OWNER_PASSWORD_HASH, password
        ):
            session["logged_in"] = True
            return redirect(url_for("new_listing"))
        error = "Wrong username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/new", methods=["GET", "POST"])
@login_required
def new_listing():
    if request.method == "POST":
        db = get_db()
        db.execute(
            "INSERT INTO listings (title, location, price, description, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                request.form["title"],
                request.form["location"],
                request.form["price"],
                request.form["description"],
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        db.commit()
        return redirect(url_for("index"))
    return render_template("new_listing.html")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)