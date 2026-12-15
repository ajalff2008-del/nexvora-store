import os
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "nexvora.db")
UPLOAD_DIR = os.path.join(APP_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "12345")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            price REAL NOT NULL DEFAULT 0,
            image TEXT DEFAULT '',
            category TEXT DEFAULT 'Дигар'
        )""")
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO products (name, description, price, category) VALUES (?, ?, ?, ?)",
                [
                    ("Соати классикӣ", "Соати зебо барои истифодаи ҳаррӯза.", 250, "Соат"),
                    ("Гӯшмонак", "Садои равшан ва тарҳи замонавӣ.", 180, "Электроника"),
                    ("Сумка", "Сумкаи услубӣ ва қулай.", 320, "Аксессуарҳо"),
                ],
            )

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    if q:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY id DESC"
    with db() as conn:
        products = conn.execute(sql, params).fetchall()
        categories = [r["category"] for r in conn.execute(
            "SELECT DISTINCT category FROM products ORDER BY category"
        ).fetchall()]
    cart_count = sum(session.get("cart", {}).values())
    return render_template("index.html", products=products, categories=categories,
                           q=q, selected_category=category, cart_count=cart_count)

@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    with db() as conn:
        exists = conn.execute("SELECT id FROM products WHERE id=?", (product_id,)).fetchone()
    if exists:
        cart = session.get("cart", {})
        key = str(product_id)
        cart[key] = cart.get(key, 0) + 1
        session["cart"] = cart
        flash("Маҳсулот ба сабад илова шуд.")
    return redirect(request.referrer or url_for("home"))

@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    items, total = [], 0
    if cart_data:
        ids = [int(x) for x in cart_data.keys()]
        placeholders = ",".join("?" for _ in ids)
        with db() as conn:
            rows = conn.execute(f"SELECT * FROM products WHERE id IN ({placeholders})", ids).fetchall()
        for p in rows:
            qty = cart_data.get(str(p["id"]), 0)
            subtotal = p["price"] * qty
            total += subtotal
            items.append({"product": p, "qty": qty, "subtotal": subtotal})
    return render_template("cart.html", items=items, total=total)

@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart_data = session.get("cart", {})
    cart_data.pop(str(product_id), None)
    session["cart"] = cart_data
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["POST"])
def checkout():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    if not name or not phone:
        flash("Ному рақами телефонро пур кунед.")
        return redirect(url_for("cart"))
    cart_data = session.get("cart", {})
    if not cart_data:
        flash("Сабад холӣ аст.")
        return redirect(url_for("home"))
    lines = []
    with db() as conn:
        ids = [int(x) for x in cart_data.keys()]
        placeholders = ",".join("?" for _ in ids)
        rows = conn.execute(f"SELECT * FROM products WHERE id IN ({placeholders})", ids).fetchall()
    total = 0
    for p in rows:
        qty = cart_data.get(str(p["id"]), 0)
        total += p["price"] * qty
        lines.append(f'{p["name"]} × {qty}')
    message = f"Салом! Ман {name}. Телефон: {phone}. Фармоиш: " + "; ".join(lines) + f". Ҳамагӣ: {total:.2f} сомонӣ"
    session["cart"] = {}
    # Change this number to your shop's WhatsApp number in international format, digits only.
    whatsapp_number = os.environ.get("WHATSAPP_NUMBER", "")
    if whatsapp_number:
        from urllib.parse import quote
        return redirect(f"https://wa.me/{whatsapp_number}?text={quote(message)}")
    flash("Фармоиш омода шуд. Барои пайваст кардани WhatsApp рақами мағозаро дар README танзим кунед.")
    return redirect(url_for("home"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Парол нодуруст аст.")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def admin():
    with db() as conn:
        products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template("admin.html", products=products)

@app.route("/admin/add", methods=["GET", "POST"])
@admin_required
def add_product():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip() or "Дигар"
        try:
            price = float(request.form.get("price", "0"))
            if price < 0: raise ValueError()
        except ValueError:
            flash("Нархро дуруст ворид кунед.")
            return redirect(url_for("add_product"))
        image_name = ""
        file = request.files.get("image")
        if file and file.filename and allowed_file(file.filename):
            image_name = secure_filename(file.filename)
            file.save(os.path.join(UPLOAD_DIR, image_name))
        if not name:
            flash("Номи маҳсулот ҳатмист.")
            return redirect(url_for("add_product"))
        with db() as conn:
            conn.execute("INSERT INTO products (name, description, price, image, category) VALUES (?, ?, ?, ?, ?)",
                         (name, description, price, image_name, category))
        flash("Маҳсулот илова шуд.")
        return redirect(url_for("admin"))
    return render_template("product_form.html", product=None)

@app.route("/admin/edit/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    with db() as conn:
        product = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not product:
        return redirect(url_for("admin"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip() or "Дигар"
        try:
            price = float(request.form.get("price", "0"))
            if price < 0: raise ValueError()
        except ValueError:
            flash("Нархро дуруст ворид кунед.")
            return redirect(url_for("edit_product", product_id=product_id))
        image_name = product["image"]
        file = request.files.get("image")
        if file and file.filename and allowed_file(file.filename):
            image_name = secure_filename(file.filename)
            file.save(os.path.join(UPLOAD_DIR, image_name))
        with db() as conn:
            conn.execute("UPDATE products SET name=?, description=?, price=?, image=?, category=? WHERE id=?",
                         (name, description, price, image_name, category, product_id))
        flash("Тағйирот сабт шуд.")
        return redirect(url_for("admin"))
    return render_template("product_form.html", product=product)

@app.route("/admin/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    with db() as conn:
        conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    flash("Маҳсулот нест карда шуд.")
    return redirect(url_for("admin"))

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
