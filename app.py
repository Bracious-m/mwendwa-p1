from flask import Flask, render_template, request, jsonify
from database import get_db
from datetime import date

app = Flask(__name__)

BUSINESS = {
    "name": "Blessed Palace Quarters",
    "phone": "0729525344",
    "tagline": "Wholesale Water, Soda & Juices"
}


# ---------- HOME PAGE ----------
@app.route("/")
def home():
    return render_template("index.html", business=BUSINESS)


# ---------- PRODUCTS ----------
@app.route("/api/products", methods=["GET"])
def get_products():
    conn = get_db()
    rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/products", methods=["POST"])
def add_product():
    data = request.get_json()
    conn = get_db()
    cur = conn.execute("""
        INSERT INTO products (name, category, unit, buying_price,
                              selling_price, stock_quantity, low_stock_threshold)
        VALUES (?,?,?,?,?,?,?)
    """, (
        data["name"], data.get("category"), data.get("unit"),
        data.get("buying_price", 0), data.get("selling_price", 0),
        data.get("stock_quantity", 0), data.get("low_stock_threshold", 10)
    ))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "id": new_id}), 201


# ---------- STOCK IN ----------
@app.route("/api/stock-in", methods=["POST"])
def stock_in():
    data = request.get_json()
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?",
                           (data["product_id"],)).fetchone()
    if not product:
        conn.close()
        return jsonify({"error": "Product not found"}), 404

    qty = int(data["quantity"])
    conn.execute("UPDATE products SET stock_quantity = stock_quantity + ? WHERE id=?",
                 (qty, data["product_id"]))
    conn.execute("""
        INSERT INTO stock_movements (product_id, type, quantity, note, date)
        VALUES (?, 'IN', ?, ?, ?)
    """, (data["product_id"], qty, data.get("note", "New delivery"),
          date.today().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({"success": True})


# ---------- SALES ----------
@app.route("/api/sales", methods=["POST"])
def record_sale():
    data = request.get_json()
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id=?",
                           (data["product_id"],)).fetchone()
    if not product:
        conn.close()
        return jsonify({"error": "Product not found"}), 404

    qty = int(data["quantity"])
    if product["stock_quantity"] < qty:
        conn.close()
        return jsonify({"error": "Not enough stock"}), 400

    total = product["selling_price"] * qty
    today = date.today().isoformat()

    conn.execute("""
        INSERT INTO sales (product_id, quantity, unit_price, total, customer, date)
        VALUES (?,?,?,?,?,?)
    """, (data["product_id"], qty, product["selling_price"], total,
          data.get("customer", "Walk-in"), today))

    conn.execute("UPDATE products SET stock_quantity = stock_quantity - ? WHERE id=?",
                 (qty, data["product_id"]))

    conn.execute("""
        INSERT INTO stock_movements (product_id, type, quantity, note, date)
        VALUES (?, 'OUT', ?, ?, ?)
    """, (data["product_id"], qty,
          f"Sale to {data.get('customer', 'Walk-in')}", today))

    conn.commit()
    new_stock = product["stock_quantity"] - qty
    conn.close()

    return jsonify({
        "success": True,
        "sale": {
            "product": product["name"],
            "quantity": qty,
            "unit_price": product["selling_price"],
            "total": total,
            "date": today
        },
        "new_stock": new_stock
    })


@app.route("/api/sales", methods=["GET"])
def list_sales():
    conn = get_db()
    rows = conn.execute("""
        SELECT s.id, p.name AS product, s.quantity, s.unit_price,
               s.total, s.customer, s.date
        FROM sales s JOIN products p ON s.product_id = p.id
        ORDER BY s.id DESC LIMIT 50
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------- WEEKLY REPORT ----------
@app.route("/api/reports/weekly", methods=["GET"])
def weekly_report():
    conn = get_db()
    rows = conn.execute("""
        SELECT strftime('%Y-W%W', date) AS week,
               SUM(total) AS total_sales,
               COUNT(*)   AS sales_count
        FROM sales
        GROUP BY week
        ORDER BY week DESC
        LIMIT 12
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/reports/top-products", methods=["GET"])
def top_products():
    conn = get_db()
    rows = conn.execute("""
        SELECT p.name AS product, SUM(s.quantity) AS units_sold,
               SUM(s.total) AS revenue
        FROM sales s JOIN products p ON s.product_id = p.id
        GROUP BY p.id
        ORDER BY revenue DESC
        LIMIT 5
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------- LOW STOCK ----------
@app.route("/api/alerts/low-stock", methods=["GET"])
def low_stock():
    conn = get_db()
    rows = conn.execute("""
        SELECT id, name, stock_quantity, low_stock_threshold
        FROM products
        WHERE stock_quantity <= low_stock_threshold
        ORDER BY stock_quantity ASC
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------- DASHBOARD ----------
@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    today = date.today().isoformat()
    conn = get_db()
    today_sales = conn.execute(
        "SELECT COALESCE(SUM(total),0) AS t FROM sales WHERE date=?",
        (today,)).fetchone()["t"]
    week_row = conn.execute("""
        SELECT COALESCE(SUM(total),0) AS t FROM sales
        WHERE strftime('%Y-W%W', date) = strftime('%Y-W%W', ?)
    """, (today,)).fetchone()["t"]
    product_count = conn.execute(
        "SELECT COUNT(*) AS c FROM products").fetchone()["c"]
    conn.close()
    return jsonify({
        "today_sales": today_sales,
        "week_sales": week_row,
        "product_count": product_count
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)