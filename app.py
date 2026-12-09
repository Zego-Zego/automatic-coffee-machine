import os
import secrets
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from functools import wraps

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config["JSON_SORT_KEYS"] = False

SUGAR_LEVELS = ["0%", "25%", "50%", "75%", "100%"]
SIZE_ORDER = ["Small", "Medium", "Large"]
SIZE_SURCHARGE = {"Small": Decimal("0.00"), "Medium": Decimal("0.75"), "Large": Decimal("1.50")}

def options_for_drink(name):
    key = (name or "").strip().lower()
    options = {
        "espresso": {"sizes": ["Small", "Medium"], "temperatures": ["Hot"], "sugar_levels": SUGAR_LEVELS},
        "americano": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "cappuccino": {"sizes": SIZE_ORDER, "temperatures": ["Hot"], "sugar_levels": SUGAR_LEVELS},
        "latte": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "mocha": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "hot chocolate": {"sizes": SIZE_ORDER, "temperatures": ["Hot"], "sugar_levels": SUGAR_LEVELS},
        "matcha latte": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "strawberry milk": {"sizes": SIZE_ORDER, "temperatures": ["Cold"], "sugar_levels": SUGAR_LEVELS},
        "thai milk tea": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "chocolate milkshake": {"sizes": ["Medium", "Large"], "temperatures": ["Cold"], "sugar_levels": SUGAR_LEVELS},
        "caramel milk": {"sizes": SIZE_ORDER, "temperatures": ["Hot", "Cold"], "sugar_levels": SUGAR_LEVELS},
        "lemon iced tea": {"sizes": SIZE_ORDER, "temperatures": ["Cold"], "sugar_levels": SUGAR_LEVELS},
    }
    return options.get(key, {"sizes": SIZE_ORDER, "temperatures": ["Hot"], "sugar_levels": SUGAR_LEVELS})

def price_for(base_price, size):
    return (Decimal(str(base_price)) + SIZE_SURCHARGE[size]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "coffee_vending_db"),
        autocommit=False,
    )

def money(value):
    return f"${Decimal(str(value)):.2f}"

app.jinja_env.filters["money"] = money

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped

def fetch_all(sql, params=()):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None

@app.route("/")
def index():
    try:
        drinks = fetch_all(
            "SELECT id, name, description, price, image_url, is_available "
            "FROM drinks ORDER BY id"
        )
        menu_options = {str(d["id"]): options_for_drink(d["name"]) for d in drinks}
        return render_template("index.html", drinks=drinks, menu_options=menu_options)
    except mysql.connector.Error:
        app.logger.exception("Could not load menu")
        return render_template("error.html", message="The menu could not be loaded. Check that XAMPP and the database are running."), 503

@app.route("/api/menu")
def api_menu():
    drinks = fetch_all(
        "SELECT id, name, description, price, image_url, is_available "
        "FROM drinks ORDER BY id"
    )
    return jsonify([{
        "id": d["id"], "name": d["name"], "description": d["description"] or "",
        "price": str(d["price"]), "image_url": d["image_url"],
        "available": bool(d["is_available"]),
        "options": options_for_drink(d["name"])
    } for d in drinks])

@app.route("/checkout", methods=["POST"])
def checkout():
    payload = request.get_json(silent=True) or {}
    items = payload.get("items", [])
    method = payload.get("payment_method", "")
    if method not in ("cash", "qr", "card"):
        return jsonify(error="Choose cash, QR payment, or card."), 400
    if not isinstance(items, list) or not items or len(items) > 60:
        return jsonify(error="Your cart is empty or contains too many items."), 400

    normalized = []
    quantity_by_drink = {}
    try:
        for item in items:
            if not isinstance(item, dict):
                raise ValueError
            drink_id = int(item["drink_id"])
            qty = int(item["quantity"])
            size = str(item.get("size", "Medium"))
            temperature = str(item.get("temperature", "Hot"))
            sugar_level = str(item.get("sugar_level", "50%"))
            if qty < 1 or qty > 10 or size not in SIZE_ORDER or temperature not in ("Hot", "Cold") or sugar_level not in SUGAR_LEVELS:
                raise ValueError
            normalized.append({
                "drink_id": drink_id, "quantity": qty, "size": size,
                "temperature": temperature, "sugar_level": sugar_level
            })
            quantity_by_drink[drink_id] = quantity_by_drink.get(drink_id, 0) + qty
        if any(q > 10 for q in quantity_by_drink.values()):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify(error="Invalid drink options or quantity. Each drink is limited to 10."), 400

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        ids = sorted(quantity_by_drink)
        placeholders = ",".join(["%s"] * len(ids))
        cur.execute(
            f"SELECT id, name, price, is_available FROM drinks WHERE id IN ({placeholders}) FOR UPDATE",
            tuple(ids)
        )
        drinks = {int(row["id"]): row for row in cur.fetchall()}
        if len(drinks) != len(ids) or any(not bool(drinks[i]["is_available"]) for i in ids):
            conn.rollback()
            return jsonify(error="One or more drinks are unavailable. Refresh the menu."), 409

        for item in normalized:
            opts = options_for_drink(drinks[item["drink_id"]]["name"])
            if item["size"] not in opts["sizes"] or item["temperature"] not in opts["temperatures"] or item["sugar_level"] not in opts["sugar_levels"]:
                conn.rollback()
                return jsonify(error=f"Invalid customization for {drinks[item['drink_id']]['name']}."), 400

        priced_items = []
        total = Decimal("0.00")
        for item in normalized:
            base = Decimal(str(drinks[item["drink_id"]]["price"]))
            unit_price = price_for(base, item["size"])
            subtotal = unit_price * item["quantity"]
            total += subtotal
            priced_items.append((item, unit_price, subtotal))

        order_number = "CV-" + datetime.now().strftime("%y%m%d%H%M%S") + "-" + secrets.token_hex(2).upper()
        cur.execute(
            "INSERT INTO orders (order_number, total_amount, status) VALUES (%s, %s, 'pending')",
            (order_number, total)
        )
        order_id = cur.lastrowid
        for item, unit_price, subtotal in priced_items:
            cur.execute(
                "INSERT INTO order_items (order_id, drink_id, quantity, unit_price, subtotal, size, temperature, sugar_level) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (order_id, item["drink_id"], item["quantity"], unit_price, subtotal,
                 item["size"], item["temperature"], item["sugar_level"])
            )
        cur.execute(
            "INSERT INTO payments (order_id, payment_method, amount, status, transaction_reference) "
            "VALUES (%s, %s, %s, 'pending', %s)",
            (order_id, method, total, "SIM-" + secrets.token_hex(5).upper())
        )
        conn.commit()
        return jsonify(order_id=order_id, order_number=order_number, total=str(total),
                       next_url=url_for("pay_order", order_id=order_id))
    except mysql.connector.Error:
        conn.rollback()
        app.logger.exception("Checkout failed")
        return jsonify(error="Checkout failed. Please apply the database migration and try again."), 500
    finally:
        cur.close()
        conn.close()

@app.route("/pay/<int:order_id>", methods=["GET", "POST"])
def pay_order(order_id):
    if request.method == "GET":
        order = fetch_one("SELECT * FROM orders WHERE id=%s", (order_id,))
        if not order:
            abort(404)
        return render_template("payment.html", order=order)
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute("SELECT * FROM orders WHERE id=%s FOR UPDATE", (order_id,))
        order = cur.fetchone()
        if not order:
            conn.rollback()
            abort(404)
        if order["status"] != "pending":
            conn.rollback()
            return redirect(url_for("receipt", order_id=order_id))
        cur.execute("SELECT * FROM payments WHERE order_id=%s ORDER BY id DESC LIMIT 1 FOR UPDATE", (order_id,))
        payment = cur.fetchone()
        if not payment or payment["status"] != "pending":
            conn.rollback()
            flash("This payment can no longer be processed.", "error")
            return redirect(url_for("receipt", order_id=order_id))

        cur.execute(
            "SELECT di.ingredient_id, i.name, di.quantity_required, oi.quantity AS order_quantity "
            "FROM order_items oi "
            "JOIN drink_ingredients di ON di.drink_id=oi.drink_id "
            "JOIN ingredients i ON i.id=di.ingredient_id "
            "WHERE oi.order_id=%s ORDER BY di.ingredient_id",
            (order_id,)
        )
        recipe_rows = cur.fetchall()
        needed = {}
        names = {}
        for row in recipe_rows:
            ingredient_id = int(row["ingredient_id"])
            amount = Decimal(str(row["quantity_required"])) * int(row["order_quantity"])
            needed[ingredient_id] = needed.get(ingredient_id, Decimal("0")) + amount
            names[ingredient_id] = row["name"]

        stock = {}
        if needed:
            ingredient_ids = sorted(needed)
            placeholders = ",".join(["%s"] * len(ingredient_ids))
            cur.execute(
                f"SELECT id, stock_quantity FROM ingredients WHERE id IN ({placeholders}) "
                "ORDER BY id FOR UPDATE",
                tuple(ingredient_ids)
            )
            stock_rows = cur.fetchall()
            stock = {int(row["id"]): Decimal(str(row["stock_quantity"])) for row in stock_rows}
        short = [names[i] for i in needed if i not in stock or stock[i] < needed[i]]
        if short:
            cur.execute("UPDATE payments SET status='failed' WHERE id=%s", (payment["id"],))
            cur.execute("UPDATE orders SET status='cancelled' WHERE id=%s", (order_id,))
            conn.commit()
            flash("Not enough stock to prepare this order: " + ", ".join(short), "error")
            return redirect(url_for("receipt", order_id=order_id))

        for ingredient_id, amount in needed.items():
            cur.execute(
                "UPDATE ingredients SET stock_quantity=stock_quantity-%s WHERE id=%s AND stock_quantity >= %s",
                (amount, ingredient_id, amount)
            )
            if cur.rowcount != 1:
                raise RuntimeError("Stock changed during payment.")
        cur.execute(
            "UPDATE payments SET status='paid', paid_at=NOW() WHERE id=%s AND status='pending'",
            (payment["id"],)
        )
        if cur.rowcount != 1:
            raise RuntimeError("Payment was already processed.")
        cur.execute("UPDATE orders SET status='preparing' WHERE id=%s AND status='pending'", (order_id,))
        if cur.rowcount != 1:
            raise RuntimeError("Order was already processed.")
        conn.commit()
        return redirect(url_for("preparing", order_id=order_id))
    except Exception:
        conn.rollback()
        app.logger.exception("Simulated payment failed")
        flash("Payment could not be completed. Please contact the administrator.", "error")
        return redirect(url_for("receipt", order_id=order_id))
    finally:
        cur.close()
        conn.close()

@app.route("/preparing/<int:order_id>")
def preparing(order_id):
    order = fetch_one("SELECT * FROM orders WHERE id=%s", (order_id,))
    if not order:
        abort(404)
    if order["status"] == "preparing":
        return render_template("preparing.html", order=order)
    return redirect(url_for("receipt", order_id=order_id))

@app.route("/complete/<int:order_id>", methods=["POST"])
def complete_order(order_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE orders SET status='completed' WHERE id=%s AND status='preparing'", (order_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("receipt", order_id=order_id))

@app.route("/receipt/<int:order_id>")
def receipt(order_id):
    order = fetch_one("SELECT o.*, p.payment_method, p.status AS payment_status, p.transaction_reference, p.paid_at "
                      "FROM orders o LEFT JOIN payments p ON p.order_id=o.id WHERE o.id=%s ORDER BY p.id DESC LIMIT 1",
                      (order_id,))
    if not order:
        abort(404)
    items = fetch_all(
        "SELECT oi.quantity, oi.unit_price, oi.subtotal, oi.size, oi.temperature, oi.sugar_level, d.name "
        "FROM order_items oi JOIN drinks d ON d.id=oi.drink_id WHERE oi.order_id=%s ORDER BY oi.id",
        (order_id,)
    )
    return render_template("receipt.html", order=order, items=items)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = fetch_one("SELECT id, username, password_hash, is_active FROM admins WHERE username=%s", (username,))
        if admin and admin["is_active"] and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = int(admin["id"])
            session["admin_username"] = admin["username"]
            conn = get_db()
            cur = conn.cursor()
            try:
                cur.execute("UPDATE admins SET last_login_at=NOW() WHERE id=%s", (admin["id"],))
                conn.commit()
            finally:
                cur.close()
                conn.close()
            return redirect(url_for("admin_dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    drinks = fetch_all("SELECT * FROM drinks ORDER BY id")
    ingredients = fetch_all("SELECT * FROM ingredients ORDER BY id")
    orders = fetch_all("SELECT o.*, p.payment_method, p.status AS payment_status FROM orders o "
                       "LEFT JOIN payments p ON p.order_id=o.id ORDER BY o.id DESC LIMIT 30")
    summary = fetch_one(
        "SELECT COUNT(*) AS order_count, COALESCE(SUM(CASE WHEN p.status='paid' THEN o.total_amount ELSE 0 END),0) AS sales "
        "FROM orders o LEFT JOIN payments p ON p.order_id=o.id"
    )
    return render_template("admin.html", drinks=drinks, ingredients=ingredients, orders=orders, summary=summary)

@app.route("/admin/drink/<int:drink_id>", methods=["POST"])
@admin_required
def update_drink(drink_id):
    try:
        price = Decimal(request.form.get("price", ""))
        if price < 0 or price > Decimal("9999.99"):
            raise ValueError
        available = 1 if request.form.get("is_available") == "1" else 0
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("UPDATE drinks SET price=%s, is_available=%s WHERE id=%s", (price, available, drink_id))
            conn.commit()
            changed = cur.rowcount
        finally:
            cur.close()
            conn.close()
        flash("Drink updated." if changed else "No drink was changed.", "success" if changed else "error")
    except (ValueError, mysql.connector.Error):
        flash("Could not update drink. Check the price and database connection.", "error")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/ingredient/<int:ingredient_id>/restock", methods=["POST"])
@admin_required
def restock(ingredient_id):
    try:
        amount = Decimal(request.form.get("amount", ""))
        if amount <= 0 or amount > Decimal("1000000"):
            raise ValueError
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("UPDATE ingredients SET stock_quantity=stock_quantity+%s WHERE id=%s", (amount, ingredient_id))
            conn.commit()
            changed = cur.rowcount
        finally:
            cur.close()
            conn.close()
        flash("Stock updated." if changed else "Ingredient not found.", "success" if changed else "error")
    except (ValueError, mysql.connector.Error):
        flash("Enter a valid positive restock amount.", "error")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/order/<int:order_id>/complete", methods=["POST"])
@admin_required
def admin_complete(order_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE orders SET status='completed' WHERE id=%s AND status='preparing'", (order_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()
    flash("Order marked completed.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/api/status")
def api_status():
    try:
        row = fetch_one("SELECT 1 AS ok")
        return jsonify(status="ok" if row else "error", database="connected" if row else "unavailable")
    except mysql.connector.Error:
        return jsonify(status="error", database="unavailable"), 503

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "0") == "1")
