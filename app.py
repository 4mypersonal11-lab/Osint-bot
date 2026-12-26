import sqlite3
import datetime
import requests
import os
import secrets
from flask import Flask, request, jsonify

app = Flask(__name__)

# ==================== CONFIG ====================
BACKEND_API_BASE = os.getenv(
    "BACKEND_API_BASE",
    "https://num-y28z.onrender.com/search?q="
)
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "CHANGE_THIS_ADMIN_SECRET")

DB_PATH = "api_resale.db"

# ==================== DB SETUP ====================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS api_keys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        api_key TEXT UNIQUE NOT NULL,
        customer_name TEXT,
        created_at TEXT,
        expires_at TEXT,
        is_active INTEGER DEFAULT 1,
        request_count INTEGER DEFAULT 0
    )''')
    conn.commit()
    conn.close()

init_db()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ==================== KEY VALIDATION ====================
def validate_api_key(api_key):
    conn = get_db()
    row = conn.execute("SELECT * FROM api_keys WHERE api_key=?", (api_key,)).fetchone()
    conn.close()

    if not row:
        return False, "Invalid API Key"
    if row["is_active"] == 0:
        return False, "API Key Disabled"

    expires_at = datetime.datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S")
    if datetime.datetime.now() > expires_at:
        return False, "API Key Expired"

    return True, row

def bump_count(api_key):
    conn = get_db()
    conn.execute("UPDATE api_keys SET request_count = request_count + 1 WHERE api_key=?", (api_key,))
    conn.commit()
    conn.close()

# ==================== PROXY ROUTE ====================
@app.route("/search", methods=["GET"])
def proxy_search():
    api_key = request.args.get("key") or request.headers.get("X-API-Key")
    query = request.args.get("q")

    if not api_key:
        return jsonify({"status": False, "error": "Missing API key"}), 401

    valid, result = validate_api_key(api_key)
    if not valid:
        return jsonify({"status": False, "error": result}), 403

    if not query:
        return jsonify({"status": False, "error": "Missing q parameter"}), 400

    try:
        backend_resp = requests.get(f"{BACKEND_API_BASE}{query}", timeout=60)
        data = backend_resp.json()
        bump_count(api_key)
        return jsonify(data), backend_resp.status_code
    except Exception as e:
        return jsonify({"status": False, "error": f"Backend error: {str(e)}"}), 502


# ==================== ADMIN AUTH ====================
def check_admin():
    secret = request.headers.get("X-Admin-Secret") or request.args.get("secret")
    return secret == ADMIN_SECRET

# ==================== ADMIN ROUTES ====================
@app.route("/admin/create", methods=["GET", "POST"])
def create_key():
    if not check_admin():
        return jsonify({"error": "Unauthorized"}), 401

    if request.method == "GET":
        customer = request.args.get("customer_name", "Unknown")
        days = int(request.args.get("days", 30))
    else:
        data = request.get_json(silent=True) or {}
        customer = data.get("customer_name", "Unknown")
        days = int(data.get("days", 30))

    new_key = "NUM-" + secrets.token_hex(8).upper()
    now = datetime.datetime.now()
    expires = now + datetime.timedelta(days=days)

    conn = get_db()
    conn.execute(
        "INSERT INTO api_keys (api_key, customer_name, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (new_key, customer, now.strftime("%Y-%m-%d %H:%M:%S"), expires.strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit(); conn.close()

    return jsonify({
        "status": True,
        "api_key": new_key,
        "customer_name": customer,
        "expires_at": expires.strftime("%Y-%m-%d %H:%M:%S")
    })

@app.route("/admin/extend", methods=["GET", "POST"])
def extend_key():
    if not check_admin():
        return jsonify({"error": "Unauthorized"}), 401

    if request.method == "GET":
        api_key = request.args.get("api_key")
        days = int(request.args.get("days", 30))
    else:
        data = request.get_json(silent=True) or {}
        api_key = data.get("api_key")
        days = int(data.get("days", 30))

    conn = get_db()
    row = conn.execute("SELECT * FROM api_keys WHERE api_key=?", (api_key,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Key not found"}), 404

    current_expiry = datetime.datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S")
    new_expiry = current_expiry + datetime.timedelta(days=days)
    conn.execute("UPDATE api_keys SET expires_at=?, is_active=1 WHERE api_key=?",
                 (new_expiry.strftime("%Y-%m-%d %H:%M:%S"), api_key))
    conn.commit(); conn.close()
    return jsonify({"status": True, "api_key": api_key, "new_expires_at": new_expiry.strftime("%Y-%m-%d %H:%M:%S")})

@app.route("/admin/disable", methods=["GET", "POST"])
def disable_key():
    if not check_admin():
        return jsonify({"error": "Unauthorized"}), 401

    if request.method == "GET":
        api_key = request.args.get("api_key")
    else:
        data = request.get_json(silent=True) or {}
        api_key = data.get("api_key")

    conn = get_db()
    conn.execute("UPDATE api_keys SET is_active=0 WHERE api_key=?", (api_key,))
    conn.commit(); conn.close()
    return jsonify({"status": True, "message": "Key disabled"})

@app.route("/admin/list", methods=["GET"])
def list_keys():
    if not check_admin():
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db()
    rows = conn.execute("SELECT * FROM api_keys").fetchall()
    conn.close()
    return jsonify({"keys": [dict(r) for r in rows]})

# ==================== HOME CHECK ====================
@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": True, "message": "API Proxy is running"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
