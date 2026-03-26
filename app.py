import sqlite3
from flask import Flask, render_template, request, redirect, session
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret_key"

menu = {
    "coffee": 400,
    "latte": 500,
    "cake": 450
}

# DB作成
def init_db():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item INTEGER,
        quantity INTEGER,
        total INTEGER,
        created_at TEXT,
        user TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    cursor.execute("INSERT INTO users (username, password) VALUES ('admin', '1234')")
    cursor.execute("INSERT INTO users (username, password) VALUES ('staff', '1111')")

    # menusテーブル
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS menus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price INTEGER,
        category TEXT
    )
    """)

    # ordersテーブル ← ★これ追加
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item INTEGER,
        quantity INTEGER,
        total INTEGER,
        created_at TEXT
    )
    """)

    # menusが空の時だけ初期データ入れる
    cursor.execute("SELECT COUNT(*) FROM menus")
    count = cursor.fetchone()[0]

    if count == 0:
        cursor.execute("INSERT INTO menus (name, price, category) VALUES ('coffee', 400, 'drink')")
        cursor.execute("INSERT INTO menus (name, price, category) VALUES ('latte', 500, 'drink')")
        cursor.execute("INSERT INTO menus (name, price, category) VALUES ('cake', 450, 'food')")

    conn.commit()
    conn.close()

@app.route("/")
def home():

    if "user" not in session:
        return redirect("/login")
    
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM menus")
    menus = cursor.fetchall()

    drink_menus = [m for m in menus if m[3] == "drink"]
    food_menus = [m for m in menus if m[3] == "food"]

    conn.close()
    print(menus)
    return render_template(
        "menu.html",
        drink_menus=drink_menus,
        food_menus=food_menus
    )

@app.route("/order", methods=["POST"])
def order():

    user = session["user"]
    menu_id = request.form["item"]
    quantity = int(request.form["quantity"])

    # DB保存
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("SELECT name, price FROM menus WHERE id=?", (menu_id,))
    menu = cursor.fetchone()

    name = menu[0]
    price = menu[1]

    total = quantity * price

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO orders (item, quantity, total, created_at, user)
        VALUES (?, ?, ?, ?, ?)
    """, (menu_id, quantity, total, now, user))

    conn.commit()
    conn.close()

    return redirect("/orders")

@app.route("/orders")
def show_orders():

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT orders.id, menus.name, orders.quantity, orders.total, orders.created_at, orders.user
    FROM orders
    JOIN menus ON orders.item = menus.id
    """)

    order_list = cursor.fetchall()

    today = datetime.now().strftime("%Y-%m-%d")

    cursor.execute(
        "SELECT SUM(total) FROM orders WHERE created_at LIKE ?",
        (today + "%",)
    )
    
    result = cursor.fetchone()[0]
    total_sales = result or 0

    conn.close()

    return render_template(
        "orders.html",
        orders=order_list,
        total_sales=total_sales
    )

@app.route("/delete/<int:order_id>")
def delete(order_id):

    if session.get("user") != "admin":
        return "権限がありません"

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))

    conn.commit()
    conn.close()

    return redirect("/orders")

@app.route("/edit/<int:order_id>")
def edit(order_id):

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = cursor.fetchone()

    conn.close()

    return render_template("edit.html", order=order)

@app.route("/update/<int:order_id>", methods=["POST"])
def update(order_id):
    menu_id = request.form["item"]
    quantity = int(request.form["quantity"])

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute( "SELECT price FROM menus WHERE id=?", (menu_id,))
    price = cursor.fetchone()[0]

    total = quantity * price
    
    cursor.execute("""
        UPDATE orders
        SET item=?, quantity=?, total=?
        WHERE id=?
    """, (menu_id, quantity, total, order_id))

    conn.commit()
    conn.close()

    return redirect("/orders")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("orders.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/")
        else:
            return "ログイン失敗"
        
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

@app.route("/add_menu")
def add_menu():
    return render_template("add_menu.html")

@app.route("/create_menu", methods=["POST"])
def create_menu():

    name = request.form["name"]
    price = request.form["price"]
    category = request.form["category"]

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO menus (name, price, category) VALUES (?, ?, ?)",
        (name, price, category)
    )

    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/menus")
def menus():

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM menus")
    menus = cursor.fetchall()

    conn.close()

    return render_template("menus.html", menus=menus)

@app.route("/edit_menu/<int:menu_id>")
def edit_menu(menu_id):

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM menus WHERE id = ?", (menu_id,))
    menu = cursor.fetchone()

    conn.close()

    return render_template("edit_menu.html", menu=menu)

@app.route("/update_menu/<int:menu_id>", methods=["POST"])
def update_menu(menu_id):

    name = request.form["name"]
    price = request.form["price"]
    category = request.form["category"]

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE menus
    SET name = ?, price = ?, category = ?
    WHERE id = ?
    """, (name, price, category, menu_id))

    conn.commit()
    conn.close()

    return redirect("/menus")

@app.route("/delete_menu/<int:menu_id>")
def delete_menu(menu_id):

    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM menus WHERE id = ?", (menu_id,))

    conn.commit()
    conn.close()

    return redirect("/menus")

if __name__ == "__main__": 
    init_db()
    app.run(debug=True)