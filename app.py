from flask import Flask, send_from_directory, request, jsonify, session, redirect
import sqlite3

app = Flask(__name__)
app.secret_key = "foodshare_project_secret_key"

# Create Database
def create_database():
    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            food TEXT,
            quantity INTEGER,
            location TEXT,
            contact TEXT
        )
    """)
    
    cursor.execute("PRAGMA table_info(donations)")
    columns = [column[1] for column in cursor.fetchall()]

    if "status" not in columns:
        cursor.execute("""
            ALTER TABLE donations
            ADD COLUMN status TEXT DEFAULT 'Pending'
        """)

    conn.commit()
    conn.close()

create_database()
def create_admin_table():
    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY,
            username TEXT,
            password TEXT
        )
    """)

    cursor.execute("""
        INSERT INTO admin (id, username, password)
        VALUES (1, 'admin', 'Foodshare@123')
        ON CONFLICT(id) DO UPDATE SET
        username='admin',
        password='Foodshare@123'
    """)

    conn.commit()
    conn.close()

create_admin_table()

@app.route("/")
def home():
    return send_from_directory(".", "website.html")


@app.route("/donate.html")
def donate():
    return send_from_directory(".", "donate.html")


@app.route("/findfood.html")
def findfood():
    return send_from_directory(".", "findfood.html")

@app.route("/check-status.html")
def check_status_page():
    return send_from_directory(".", "check_status.html")


@app.route("/donate", methods=["POST"])
def save_donation():

    name = request.form["name"]
    food = request.form["food"]
    quantity = request.form["quantity"]
    location = request.form["location"]
    contact = request.form["contact"]

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO donations
        (name, food, quantity, location, contact)
        VALUES (?, ?, ?, ?, ?)
    """, (name, food, quantity, location, contact))
    


    conn.commit()
    conn.close()

    return "Food Donation Saved Successfully!"

@app.route("/search-food")
def search_food():

    location = request.args.get("location", "")

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT food, quantity, location, contact FROM donations WHERE location LIKE ?",
        ("%" + location + "%",)
    )

    foods = cursor.fetchall()
    conn.close()

    return jsonify(foods)
@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login.html")
    return send_from_directory(".","admin.html")

@app.route("/change-password-page")
def change_password_page():
    if not session.get("admin"):
        return redirect("/login.html")

    return send_from_directory(".", "change_password.html")


@app.route("/change-password", methods=["POST"])
def change_password():

    if not session.get("admin"):
        return redirect("/login.html")

    old_password = request.form["old_password"]
    new_password = request.form["new_password"]
    confirm_password = request.form["confirm_password"]

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute("SELECT password FROM admin WHERE id=1")
    result = cursor.fetchone()

    if not result or old_password != result[0]:
        conn.close()
        return "Incorrect Old Password!"

    if new_password != confirm_password:
        conn.close()
        return "New Passwords Do Not Match!"

    if len(new_password) < 8:
        conn.close()
        return "Password must contain at least 8 characters!"

    cursor.execute(
        "UPDATE admin SET password=? WHERE id=1",
        (new_password,)
    )

    conn.commit()
    conn.close()

    return "Password Changed Successfully! Please Login Again."

@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/login.html")


@app.route("/admin-data")
def admin_data():
    if not session.get("admin"):
        return jsonify({"error": "Unauthorized"}),401

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, food, quantity, location, contact, status
        FROM donations
    """)

    donations = cursor.fetchall()
    conn.close()

    return jsonify(donations)

@app.route("/check-donation-status", methods=["GET"])
def check_donation_status():

    contact = request.args.get("contact", "").strip()

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT food, quantity, location, status FROM donations WHERE contact=?",
        (contact,)
    )

    donations = cursor.fetchall()
    conn.close()

    return jsonify(donations)

@app.route("/update-status/<int:id>", methods=["POST"])
def update_status(id):

    if not session.get("admin"):
        return jsonify({"error": "Unauthorized"}), 401

    status = request.form.get("status")

    if status not in ["Pending", "Approved", "Completed"]:
        return jsonify({"error": "Invalid Status"}), 400

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE donations SET status=? WHERE id=?",
        (status, id)
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Status Updated Successfully!"})

@app.route("/delete-donation/<int:id>", methods=["POST"])
def delete_donation(id):

    if not session.get("admin"):
        return redirect("/login.html")


    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM donations WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/login.html")
def login_page():
    return send_from_directory(".", "login.html")

@app.route("/admin-login", methods=["POST"])
def admin_login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    conn = sqlite3.connect("foodshare.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT password FROM admin WHERE username=?",
        (username,)
    )

    result = cursor.fetchone()
    conn.close()

    if result and password == result[0]:
        session["admin"] = True
        return redirect("/admin")

    return "Invalid Username or Password. Please try again."



if __name__ == "__main__":
    app.run(debug=True)
    