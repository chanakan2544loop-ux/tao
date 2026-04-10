import os
import secrets
import sqlite3
import tempfile
from datetime import datetime, timezone
from functools import wraps

from flask import (
    Flask, flash, g, redirect, render_template, request, session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "database", "sarakham_lead_from.db")
DB_PATH = os.getenv("DB_PATH", DEFAULT_DB_PATH)

# If the default code directory is read-only (for example, AWS Lambda /var/task),
# fallback to a writable temp directory.
db_dir = os.path.dirname(DB_PATH)
try:
    os.makedirs(db_dir, exist_ok=True)
except PermissionError:
    db_dir = None

if db_dir is None or not os.access(db_dir, os.W_OK):
    tmp_dir = os.path.join(tempfile.gettempdir(), "sarakham_lead_from")
    os.makedirs(tmp_dir, exist_ok=True)
    DB_PATH = os.path.join(tmp_dir, os.path.basename(DEFAULT_DB_PATH))

DEFAULT_ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "Homefour4")
DEFAULT_ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "lovetaocn188IP")

ALLOWED_CUSTOMER_TYPES = ("สนใจสินค้า", "สอบถามบริการ")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key-in-production")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT NOT NULL,
            customer_type TEXT NOT NULL,
            note TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    db.commit()

    cur = db.execute("SELECT id FROM admins WHERE username = ?", (DEFAULT_ADMIN_USERNAME,))
    if cur.fetchone() is None:
        db.execute(
            "INSERT INTO admins (username, password_hash, created_at) VALUES (?, ?, ?)",
            (
                DEFAULT_ADMIN_USERNAME,
                generate_password_hash(DEFAULT_ADMIN_PASSWORD),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        db.commit()

    db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("กรุณาเข้าสู่ระบบก่อนใช้งานหลังบ้าน", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped_view


def get_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf(token: str) -> bool:
    return bool(token) and token == session.get("_csrf_token")


@app.context_processor
def inject_globals():
    return {
        "csrf_token": get_csrf_token(),
        "admin_logged_in": session.get("admin_logged_in", False),
        "admin_username": session.get("admin_username"),
    }


@app.route("/")
def home():
    return render_template("index.html", active_page="home")


@app.route("/lead", methods=["POST"])
def create_lead():
    if not validate_csrf(request.form.get("csrf_token", "")):
        flash("โทเคนไม่ถูกต้อง กรุณาลองใหม่อีกครั้ง", "error")
        return redirect(url_for("home", _anchor="form"))

    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    customer_type = request.form.get("customer_type", "").strip()
    note = request.form.get("note", "").strip()

    errors = []
    if not full_name or len(full_name) < 2:
        errors.append("กรุณากรอกชื่อ-นามสกุลให้ถูกต้อง")
    if not phone or len(phone) < 8 or len(phone) > 20:
        errors.append("กรุณากรอกเบอร์โทรศัพท์ให้ถูกต้อง")
    if not email or "@" not in email or "." not in email:
        errors.append("กรุณากรอกอีเมลให้ถูกต้อง")
    if customer_type not in ALLOWED_CUSTOMER_TYPES:
        errors.append("กรุณาเลือกประเภทลูกค้า")
    if len(note) > 1000:
        errors.append("หมายเหตุต้องไม่เกิน 1000 ตัวอักษร")

    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("home", _anchor="form"))

    db = get_db()
    db.execute(
        """
        INSERT INTO customers (full_name, phone, email, customer_type, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            full_name,
            phone,
            email,
            customer_type,
            note,
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
        ),
    )
    db.commit()

    flash("บันทึกข้อมูลลูกค้าเรียบร้อยแล้ว", "success")
    return redirect(url_for("home", _anchor="form"))


@app.route("/admin")
def admin_root():
    if session.get("admin_logged_in"):
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("admin_login"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token", "")):
            flash("โทเคนไม่ถูกต้อง กรุณาลองใหม่อีกครั้ง", "error")
            return redirect(url_for("admin_login"))

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()
        admin = db.execute(
            "SELECT * FROM admins WHERE username = ?",
            (username,),
        ).fetchone()

        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_logged_in"] = True
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash("เข้าสู่ระบบสำเร็จ", "success")
            return redirect(url_for("admin_dashboard"))

        flash("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง", "error")

    return render_template("admin_login.html", active_page="admin-login")


@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    query = request.args.get("q", "").strip()
    customer_type = request.args.get("type", "").strip()

    sql = "SELECT * FROM customers WHERE 1=1"
    params = []

    if query:
        sql += """
            AND (
                full_name LIKE ? OR
                phone LIKE ? OR
                email LIKE ? OR
                customer_type LIKE ? OR
                note LIKE ?
            )
        """
        like_query = f"%{query}%"
        params.extend([like_query] * 5)

    if customer_type in ALLOWED_CUSTOMER_TYPES:
        sql += " AND customer_type = ?"
        params.append(customer_type)

    sql += " ORDER BY datetime(created_at) DESC, id DESC"

    db = get_db()
    customers = db.execute(sql, params).fetchall()

    stats = {
        "total": db.execute("SELECT COUNT(*) AS count FROM customers").fetchone()["count"],
        "interested": db.execute(
            "SELECT COUNT(*) AS count FROM customers WHERE customer_type = ?",
            (ALLOWED_CUSTOMER_TYPES[0],),
        ).fetchone()["count"],
        "service": db.execute(
            "SELECT COUNT(*) AS count FROM customers WHERE customer_type = ?",
            (ALLOWED_CUSTOMER_TYPES[1],),
        ).fetchone()["count"],
    }

    return render_template(
        "admin_dashboard.html",
        active_page="admin-dashboard",
        customers=customers,
        stats=stats,
        query=query,
        selected_type=customer_type,
    )


@app.route("/admin/customer/<int:customer_id>")
@login_required
def customer_detail(customer_id):
    db = get_db()
    customer = db.execute(
        "SELECT * FROM customers WHERE id = ?",
        (customer_id,),
    ).fetchone()

    if customer is None:
        flash("ไม่พบข้อมูลลูกค้า", "error")
        return redirect(url_for("admin_dashboard"))

    return render_template("customer_detail.html", active_page="admin-dashboard", customer=customer)


@app.route("/admin/logout")
@login_required
def admin_logout():
    session.clear()
    flash("ออกจากระบบเรียบร้อยแล้ว", "success")
    return redirect(url_for("home"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
