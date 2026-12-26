import requests
import sqlite3
import datetime
import time
import asyncio
import re
import os
from collections import defaultdict
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, BotCommand, MenuButtonCommands
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# ==================== CONFIG ====================
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_FALLBACK_TOKEN")
SUPER_ADMIN_ID = int(os.getenv("SUPER_ADMIN_ID", "8786686789"))
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "@heart_of_public")
DEVELOPER_CHANNEL = os.getenv("DEVELOPER_CHANNEL", "@sufiyanr31")
CHANNEL_1 = os.getenv("CHANNEL_1", "@biggest_4_public")
CHANNEL_2 = os.getenv("CHANNEL_2", "@sufiyanr31")
UPI_ID = os.getenv("UPI_ID", "trillionadillllxyz@fam")
UPI_NAME = os.getenv("UPI_NAME", "Mohammad Adil")

# ✅ Naya TG ID API (SevenPrime)
TG_ID_API_BASE = os.getenv("TG_ID_API_BASE", "https://api.sevenprime.site/index.php")
TG_ID_API_KEY = os.getenv("TG_ID_API_KEY", "PRIME-A0A72F470E04")

DEFAULT_NUM_API = "https://num-y28z.onrender.com/search?q="
DEFAULT_NUM_API_2 = os.getenv("DEFAULT_NUM_API_2", "")
DEFAULT_AADHAR_API = "https://sra-num-aadhar-info-api-main-rose.vercel.app/search?q="

VEHICLE_API = "https://vehicleinfo-byrack.vercel.app/api?search="
SPINNY_PAN_API = "https://spinny-api-i23c.onrender.com"
UPI_API = "https://upi-info-api-9odj.onrender.com"
UPI_API_KEY = "LIFETIME"

AUTO_DELETE_SECONDS = int(os.getenv("AUTO_DELETE_SECONDS", "30"))
YOUR_GROUP_LINK = "https://t.me/+KOjknYWGPvtkOWQx"
OWNER_TG_LINK = f"https://t.me/{OWNER_USERNAME.replace('@', '')}"

PLANS = {
    "10": {"credits": 10, "price": 30},
    "25": {"credits": 25, "price": 70},
    "50": {"credits": 50, "price": 130},
    "100": {"credits": 100, "price": 250},
}

SMALL_CAPS_MAP = {
    'a': 'ᴀ', 'b': 'ʙ', 'c': 'ᴄ', 'd': 'ᴅ', 'e': 'ᴇ', 'f': 'ꜰ', 'g': 'ɢ', 'h': 'ʜ', 'i': 'ɪ', 'j': 'ᴊ', 'k': 'ᴋ', 'l': 'ʟ', 'm': 'ᴍ', 'n': 'ɴ',
    'o': 'ᴏ', 'p': 'ᴘ', 'q': 'ǫ', 'r': 'ʀ', 's': 's', 't': 'ᴛ', 'u': 'ᴜ', 'v': 'ᴠ', 'w': 'ᴡ', 'x': 'x', 'y': 'ʏ', 'z': 'ᴢ',
    'A': 'ᴀ', 'B': 'ʙ', 'C': 'ᴄ', 'D': 'ᴅ', 'E': 'ᴇ', 'F': 'ꜰ', 'G': 'ɢ', 'H': 'ʜ', 'I': 'ɪ', 'J': 'ᴊ', 'K': 'ᴋ', 'L': 'ʟ', 'M': 'ᴍ', 'N': 'ɴ',
    'O': 'ᴏ', 'P': 'ᴘ', 'Q': 'ǫ', 'R': 'ʀ', 'S': 's', 'T': 'ᴛ', 'U': 'ᴜ', 'V': 'ᴠ', 'W': 'ᴡ', 'X': 'x', 'Y': 'ʏ', 'Z': 'ᴢ',
}
def scp(text): return ''.join(SMALL_CAPS_MAP.get(ch, ch) for ch in str(text))
LINE = "━━━━━━━━━━━━━━━━━━━━━━━━━"

# ==================== CACHING & RATE LIMIT ====================
_vehicle_cache = {}
_cache_ttl = 600

_user_last_search = defaultdict(list)
RATE_LIMIT = 5
RATE_WINDOW = 60

def check_rate_limit(user_id):
    now = time.time()
    _user_last_search[user_id] = [t for t in _user_last_search[user_id] if now - t < RATE_WINDOW]
    if len(_user_last_search[user_id]) >= RATE_LIMIT:
        return False
    _user_last_search[user_id].append(now)
    return True

# ==================== DB ====================
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, credits INTEGER, total_searches INTEGER DEFAULT 0, join_date TEXT, refer_by INTEGER DEFAULT 0, join_bonus_claimed INTEGER DEFAULT 0, has_referred INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY)''')
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS banned_users (user_id INTEGER PRIMARY KEY)''')
    c.execute('''CREATE TABLE IF NOT EXISTS search_history (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, search_type TEXT, search_query TEXT, search_date TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS src_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, created_at TEXT)''')
    conn.commit()
    c.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (SUPER_ADMIN_ID,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('num_api', ?)", (DEFAULT_NUM_API,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('num_api_2', ?)", (DEFAULT_NUM_API_2,))
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('aadhar_api', ?)", (DEFAULT_AADHAR_API,))
    c.execute("UPDATE users SET credits = 9999999")
    conn.commit(); conn.close()
init_db()

def get_setting(key):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key=?", (key,))
    val = c.fetchone(); conn.close()
    return val[0] if val else ""

def set_setting(key, value):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit(); conn.close()

def get_user(user_id):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT credits, total_searches, join_date, refer_by, join_bonus_claimed, has_referred FROM users WHERE user_id=?", (user_id,))
    res = c.fetchone(); conn.close(); return res

def add_user(user_id, refer_by=0):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    date = datetime.datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
    if not c.fetchone():
        c.execute("INSERT INTO users (user_id, credits, join_date, refer_by, join_bonus_claimed) VALUES (?, ?, ?, ?, 1)", (user_id, 9999999, date, refer_by))
        conn.commit()
    conn.close()

def adjust_credits(user_id, amount):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (amount, user_id))
    conn.commit(); conn.close()

def deduct_credit(user_id):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("UPDATE users SET credits = credits - 1, total_searches = total_searches + 1 WHERE user_id=? AND credits > 0", (user_id,))
    conn.commit(); conn.close()

def log_search(user_id, search_type, query):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT INTO search_history (user_id, search_type, search_query, search_date) VALUES (?, ?, ?, ?)", (user_id, search_type, query, date))
    conn.commit(); conn.close()

def is_admin(user_id):
    if user_id == SUPER_ADMIN_ID: return True
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT user_id FROM admins WHERE user_id=?", (user_id,))
    res = c.fetchone(); conn.close(); return bool(res)

def is_banned(user_id):
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT user_id FROM banned_users WHERE user_id=?", (user_id,))
    res = c.fetchone(); conn.close(); return bool(res)

async def is_user_joined(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_admin(user_id): return True
    try:
        m1 = await ctx.bot.get_chat_member(chat_id=CHANNEL_1, user_id=user_id)
        m2 = await ctx.bot.get_chat_member(chat_id=CHANNEL_2, user_id=user_id)
        return m1.status in ['member', 'administrator', 'creator'] and m2.status in ['member', 'administrator', 'creator']
    except: return False

async def auto_delete_message(ctx: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int):
    await asyncio.sleep(AUTO_DELETE_SECONDS)
    try: await ctx.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except: pass

# ==================== API FETCHERS ====================
def fetch_num(api_url, query):
    try:
        r = requests.get(f"{api_url}{query}", timeout=60).json()
        if r.get("count", 0) > 0 and "results" in r: return r
        return None
    except: return None

# ✅ Updated fetch_tg (SevenPrime API)
def fetch_tg(tg_id):
    try:
        params = {
            "key": TG_ID_API_KEY,
            "tgidonly": tg_id
        }
        r = requests.get(TG_ID_API_BASE, params=params, timeout=30).json()
        if r.get("status") is True or r.get("success") is True:
            return r
        if any(k in r for k in ("user_id", "phone", "data", "result")):
            return r
        return None
    except: return None

def fetch_vehicle(vnum):
    if vnum in _vehicle_cache:
        ts, data = _vehicle_cache[vnum]
        if time.time() - ts < _cache_ttl:
            return data
    try:
        r = requests.get(f"{VEHICLE_API}{vnum}", timeout=60).json()
        resp = r.get("response")
        if resp and resp.get("regNo"):
            _vehicle_cache[vnum] = (time.time(), resp)
            return resp
        return None
    except: return None

def fetch_pan(pan):
    try:
        r = requests.get(f"{SPINNY_PAN_API}/pan?pan_number={pan}", timeout=60).json()
        return r if r.get("success") else None
    except: return None

def fetch_upi(upi_id):
    try:
        r = requests.get(f"{UPI_API}/api/upi/check", params={"api_key": UPI_API_KEY, "upi_id": upi_id}, timeout=60).json()
        return r if r.get("status") == "success" else None
    except: return None

# ==================== KEYBOARDS ====================
def get_main_keyboard(user_id):
    kb = [
        [KeyboardButton("🟢 📱 NUMBER INFO"), KeyboardButton("🔵 🆔 AADHAAR INFO")],
        [KeyboardButton("🟣 ✈️ TG TO NUMBER"), KeyboardButton("🟠 👨‍👩‍👧‍👦 FAMILY INFO")],
        [KeyboardButton("🚗 VEHICLE INFO"), KeyboardButton("🪪 PAN INFO")],
        [KeyboardButton("💳 UPI CHECK"), KeyboardButton("📱 UPI SCAN")],
        [KeyboardButton("🟡 💰 BALANCE"), KeyboardButton("🟢 🛒 BUY CREDITS")],
        [KeyboardButton("💻 ʙᴜʏ sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ"), KeyboardButton("🔌 ʙᴜʏ ᴀᴘɪ")],
        [KeyboardButton("🔵 🔗 REFERRAL")]
    ]
    if is_admin(user_id): kb.append([KeyboardButton("👑 ADMIN PANEL")])
    return ReplyKeyboardMarkup(kb, resize_keyboard=True)

def get_cancel_keyboard():
    return ReplyKeyboardMarkup([[KeyboardButton("🔴 🚫 CANCEL")]], resize_keyboard=True)

def get_admin_keyboard():
    kb = [
        [KeyboardButton("🟡 📣 BROADCAST"), KeyboardButton("🔵 📊 STATS")],
        [KeyboardButton("🟢 💎 ADD POINTS"), KeyboardButton("🔴 ❌ REMOVE POINTS")],
        [KeyboardButton("⚙️ CHANGE API")],
        [KeyboardButton("♾️ UNLIMITED CREDITS"), KeyboardButton("🟣 📊 RECORDS")],
        [KeyboardButton("🔴 🚫 BAN USER"), KeyboardButton("🟢 ✅ UNBAN USER")],
        [KeyboardButton("🏠 MAIN MENU")]
    ]
    return ReplyKeyboardMarkup(kb, resize_keyboard=True)

async def send_no_credit_msg(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("🛒 Buy Credits Now", callback_data="buy_credits")]]
    text = "❌ **0 Credits!**\n\nPehle credit buy kar fir search kar 😎"
    if update.callback_query: await update.callback_query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
    else: await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

# ==================== COMMANDS ====================
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    ctx.user_data.pop('pending_action', None)  # reset mode
    if is_banned(user_id): return await update.message.reply_text("🚫 **You are banned.**", parse_mode="Markdown")
    refer_by = int(ctx.args[0]) if ctx.args and ctx.args[0].isdigit() else 0
    add_user(user_id, refer_by)
    user = get_user(user_id)

    if not await is_user_joined(update, ctx):
        kb = [
            [InlineKeyboardButton("🔴 Join Channel 1", url=f"https://t.me/{CHANNEL_1.replace('@', '')}")],
            [InlineKeyboardButton("🔴 Join Channel 2", url=f"https://t.me/{CHANNEL_2.replace('@', '')}")],
            [InlineKeyboardButton("🟢 ✅ VERIFY JOIN", callback_data="verify_join")]
        ]
        return await update.message.reply_text(f"⚠️ *{scp('ACCESS DENIED')}* ⚠️\n\nBhai pehle dono channel join kar, fir verify kar!", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

    text = (f"🔥 *{scp('PREMIUM OSINT BOT')}* 🔥\n\n"
            f"✨ *{scp('Welcome')}, {update.effective_user.first_name}!*\n\n"
            f"⭐ *{scp('User ID')}:* `{user_id}`\n"
            f"💎 *{scp('Credits')}:* {user[0]}\n"
            f"👑 *{scp('Owner')}:* <b>{OWNER_USERNAME}</b>\n\n"
            f"{LINE}\n⚡ *{scp('Cost')}:* 1 {scp('Credit/Search')}\n\n"
            f"👇 *{scp('Use buttons below to start')}*")
    await update.message.reply_text(text, reply_markup=get_main_keyboard(user_id), parse_mode="HTML")

async def verify_join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    if await is_user_joined(update, ctx):
        await query.message.delete(); await start(update, ctx)
    else: await query.answer("❌ Bhai pehle dono channel join kar, fir verify kar!", show_alert=True)

async def admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("🟢 💬 Contact Admin", url=OWNER_TG_LINK)]]
    await update.message.reply_text("👑 **CONTACT ADMIN** 👑\n\nClick below to message the owner directly.", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def admin_command(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return await admin(update, ctx)
    else: await update.message.reply_text("⚙️ **Admin Control Panel**", reply_markup=get_admin_keyboard(), parse_mode="Markdown")

async def admin_change_api(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    kb = [
        [InlineKeyboardButton("🟢 Primary Number API", callback_data="api_num")],
        [InlineKeyboardButton("🔵 Secondary Number API", callback_data="api_num_2")],
        [InlineKeyboardButton("🟣 Aadhar API", callback_data="api_aadhar")]
    ]
    await update.message.reply_text("⚙️ **CHANGE API SETTINGS**\n\nSelect which API you want to update:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def admin_add_credits_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    await update.message.reply_text("💎 **Add Credits**\n\nFormat: `USER_ID AMOUNT`", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def admin_remove_credits_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    await update.message.reply_text("❌ **Remove Credits**\n\nFormat: `USER_ID AMOUNT`", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def admin_ban_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    await update.message.reply_text("🚫 **Ban User**\n\nFormat: `USER_ID`", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def admin_unban_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    await update.message.reply_text("✅ **Unban User**\n\nFormat: `USER_ID`", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def admin_broadcast_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    ctx.user_data['awaiting_broadcast'] = True
    await update.message.reply_text("📣 **Broadcast**\n\nType the message to send to all users.", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def admin_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    total_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_searches = c.execute("SELECT COALESCE(SUM(total_searches),0) FROM users").fetchone()[0]
    conn.close()
    await update.message.reply_text(f"📊 **Bot Statistics**\n\n👥 Total Users: {total_users}\n🔍 Total Searches: {total_searches}", parse_mode="Markdown", reply_markup=get_admin_keyboard())

async def admin_records(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT user_id, COUNT(id) FROM search_history GROUP BY user_id ORDER BY COUNT(id) DESC LIMIT 20")
    users = c.fetchall(); conn.close()
    if not users: return await update.message.reply_text("❌ **No search records found.**", parse_mode="Markdown")
    text, kb = "🟣 *SEARCH RECORDS* 🟣\n\n", []
    for uid, count in users:
        text += f"👤 ID: `{uid}` - {count} Searches\n"
        kb.append([InlineKeyboardButton(f"🔍 See {uid}'s History", callback_data=f"history_{uid}")])
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def admin_api_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    msg = await update.message.reply_text("⚙️ **Checking APIs...**")
    num_status, aadhar_status = "🔴", "🔴"
    try: num_status = "🟢" if requests.get(f"{get_setting('num_api')}9876543210", timeout=15).status_code == 200 else "🔴"
    except: pass
    try: aadhar_status = "🟢" if requests.get(f"{get_setting('aadhar_api')}123456789012", timeout=15).status_code == 200 else "🔴"
    except: pass
    await msg.edit_text(f"⚙️ *API STATUS* ⚙️\n\n📱 Number API: {num_status}\n🆔 Aadhar API: {aadhar_status}", parse_mode="Markdown")

async def process_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id): return
    msg = update.message
    conn = sqlite3.connect('users.db'); c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall(); conn.close()
    success, failed = 0, 0
    status = await update.message.reply_text(f"📣 Broadcasting to {len(users)} users...")
    for (uid,) in users:
        try: await msg.copy(chat_id=uid); success += 1; await asyncio.sleep(0.1)
        except: failed += 1
    await status.edit_text(f"✅ **Broadcast Complete!**\n\nSent: {success}\nFailed: {failed}", parse_mode="Markdown")

# ==================== MESSAGE HANDLER ====================
async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    if is_banned(user_id): return

    if is_admin(user_id) and ctx.user_data.get('awaiting_api_url'):
        api_type = ctx.user_data['awaiting_api_url']
        new_url = text.strip()
        if new_url.startswith("http"):
            set_setting(api_type, new_url)
            ctx.user_data['awaiting_api_url'] = None
            await update.message.reply_text(f"✅ **API Updated!**\n\n`{api_type}` = `{new_url}`", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
        else:
            await update.message.reply_text("❌ Invalid URL!", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
        return

    if is_admin(user_id) and ctx.user_data.get('awaiting_broadcast'):
        ctx.user_data['awaiting_broadcast'] = False
        return await process_broadcast(update, ctx)

    if text in ["🔴 🚫 CANCEL", "🏠 MAIN MENU"]:
        ctx.user_data.pop('pending_action', None)
        return await start(update, ctx)

    if is_admin(user_id):
        try:
            parts = text.split()
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                uid, amt = int(parts[0]), int(parts[1])
                adjust_credits(uid, amt)
                await update.message.reply_text(f"✅ Added {amt} credits to `{uid}`", reply_markup=get_admin_keyboard(), parse_mode="Markdown")
                try: await ctx.bot.send_message(uid, f"🎉 Admin added **{amt} Credits**!", parse_mode="Markdown")
                except: pass
                return
        except: pass

    if text == "🟡 💰 BALANCE":
        user = get_user(user_id)
        return await update.message.reply_text(f"💎 **Balance:** {user[0]} Credits\n🔍 **Searches:** {user[1]}", reply_markup=get_main_keyboard(user_id), parse_mode="Markdown")

    if text == "🟢 🛒 BUY CREDITS":
        kb = [
            [InlineKeyboardButton("💎 10 CR - ₹30", callback_data="buy_10"), InlineKeyboardButton("💎 25 CR - ₹70", callback_data="buy_25")],
            [InlineKeyboardButton("💎 50 CR - ₹130", callback_data="buy_50"), InlineKeyboardButton("💎 100 CR - ₹250", callback_data="buy_100")],
            [InlineKeyboardButton("👑 Contact Owner", url=OWNER_TG_LINK)]
        ]
        return await update.message.reply_text("🛒 **BUY CREDITS**\n\nSelect a plan:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

    if text == "💻 ʙᴜʏ sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ":
        conn = sqlite3.connect('users.db')
        try: conn.execute("INSERT INTO src_requests (user_id, created_at) VALUES (?, ?)", (user_id, datetime.datetime.now().isoformat())); conn.commit()
        except: pass
        finally: conn.close()
        kb = [[InlineKeyboardButton("💬 Message Owner", url=OWNER_TG_LINK)]]
        return await update.message.reply_text("💻 **BUY SOURCE CODE**\n\nClick below to message Owner:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

    if text == "🔌 ʙᴜʏ ᴀᴘɪ":
        kb = [[InlineKeyboardButton("💬 Message Owner", url=OWNER_TG_LINK)]]
        return await update.message.reply_text("🔌 **BUY API**\n\nClick below to message Owner:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

    if text == "🔵 🔗 REFERRAL":
        bot_info = await ctx.bot.get_me()
        return await update.message.reply_text(f"🔗 **Your Referral Link:**\n`https://t.me/{bot_info.username}?start={user_id}`\n\nShare and get 2 credits per join!", reply_markup=get_main_keyboard(user_id), parse_mode="Markdown")

    if text in ["🟢 📱 NUMBER INFO", "🔵 🆔 AADHAAR INFO", "🟣 ✈️ TG TO NUMBER", "🟠 👨‍👩‍👧‍👦 FAMILY INFO",
                "🚗 VEHICLE INFO", "🪪 PAN INFO", "💳 UPI CHECK", "📱 UPI SCAN"]:
        if not await is_user_joined(update, ctx): return
        if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)

        # ✅ Map button -> internal action
        action_map = {
            "🟢 📱 NUMBER INFO": "num",
            "🔵 🆔 AADHAAR INFO": "aadhar",
            "🟣 ✈️ TG TO NUMBER": "tg",
            "🟠 👨‍👩‍👧‍👦 FAMILY INFO": "aadhar",
            "🚗 VEHICLE INFO": "vehicle",
            "🪪 PAN INFO": "pan",
            "💳 UPI CHECK": "upi",
            "📱 UPI SCAN": "num",
        }
        ctx.user_data['pending_action'] = action_map[text]

        prompts = {
            "🟢 📱 NUMBER INFO": "📱 **Send 10-digit Mobile Number:**\nExample: `9999911111` or `+919999911111`",
            "🔵 🆔 AADHAAR INFO": "🆔 **Send 12-digit Aadhaar:**\nExample: `123456789012`",
            "🟣 ✈️ TG TO NUMBER": "✈️ **Send Telegram ID:**\nExample: `8518042438`",
            "🟠 👨‍👩‍👧‍👦 FAMILY INFO": "👨‍👩‍👧‍👦 **Send 12-digit Aadhaar:**\nExample: `123456789012`",
            "🚗 VEHICLE INFO": "🚗 **Send Vehicle Registration Number:**\nExample: `GJ27ED6235` or `MH12AB1234`",
            "🪪 PAN INFO": "🪪 **Send 10-character PAN Number:**\nExample: `BQNPA4960M`",
            "💳 UPI CHECK": "💳 **Send UPI ID:**\nExample: `9365723794@ybl` or `name@okhdfcbank`",
            "📱 UPI SCAN": "📱 **Send 10-digit Mobile Number:**\nExample: `8967844123`"
        }
        return await update.message.reply_text(prompts[text], reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

    if is_admin(user_id):
        if text == "👑 ADMIN PANEL": return await admin_command(update, ctx)
        elif text == "♾️ UNLIMITED CREDITS":
            adjust_credits(user_id, 9999999)
            return await update.message.reply_text("♾️ Unlimited Credits Added!", reply_markup=get_admin_keyboard())
        elif text == "🟣 📊 RECORDS": return await admin_records(update, ctx)
        elif text == "🔵 📊 STATS": return await admin_stats(update, ctx)
        elif text == "⚙️ CHANGE API": return await admin_change_api(update, ctx)
        elif text == "🔵 ⚙️ API STATUS": return await admin_api_status(update, ctx)
        elif text == "🟢 💎 ADD POINTS": return await admin_add_credits_start(update, ctx)
        elif text == "🔴 ❌ REMOVE POINTS": return await admin_remove_credits_start(update, ctx)
        elif text == "🔴 🚫 BAN USER": return await admin_ban_start(update, ctx)
        elif text == "🟢 ✅ UNBAN USER": return await admin_unban_start(update, ctx)
        elif text == "🟡 📣 BROADCAST": return await admin_broadcast_start(update, ctx)

    clean_text = text.replace(" ", "").replace("-", "").strip()
    if clean_text.startswith("+91"): clean_text = clean_text[3:]
    elif clean_text.startswith("91") and len(clean_text) == 12: clean_text = clean_text[2:]

    # rate limit check
    if not check_rate_limit(user_id):
        return await update.message.reply_text("⏳ **Rate limit!** Wait 1 minute before next search.", parse_mode="Markdown")

    # ✅ Agar button ka pending action hai to priority usi ko do
    pending = ctx.user_data.pop('pending_action', None)
    if pending == "tg":
        if clean_text.isdigit():
            return await do_search_tg(update, ctx, clean_text)
        else:
            return await update.message.reply_text("❌ **Invalid Telegram ID.** Sirf numbers bhejo.", parse_mode="Markdown")
    elif pending == "num":
        if clean_text.isdigit() and len(clean_text) == 10:
            return await do_search_num(update, ctx, clean_text)
        else:
            return await update.message.reply_text("❌ **Invalid Number.** 10-digit mobile bhejo.", parse_mode="Markdown")
    elif pending == "aadhar":
        if clean_text.isdigit() and len(clean_text) == 12:
            return await do_search_aadhar(update, ctx, clean_text)
        else:
            return await update.message.reply_text("❌ **Invalid Aadhaar.** 12-digit bhejo.", parse_mode="Markdown")
    elif pending == "pan":
        if len(clean_text) == 10:
            return await do_search_pan(update, ctx, clean_text.upper())
        else:
            return await update.message.reply_text("❌ **Invalid PAN.** 10-character bhejo.", parse_mode="Markdown")
    elif pending == "vehicle":
        if len(clean_text) >= 6:
            return await do_search_vehicle(update, ctx, clean_text.upper())
        else:
            return await update.message.reply_text("❌ **Invalid Vehicle No.**", parse_mode="Markdown")
    elif pending == "upi":
        if "@" in text:
            return await do_search_upi(update, ctx, text.strip())
        else:
            return await update.message.reply_text("❌ **Invalid UPI ID.** Example: `name@ybl`", parse_mode="Markdown")

    # Fallback auto detect (jab bina button ke direct type kare)
    if "@" in text:
        await do_search_upi(update, ctx, text.strip())
    elif clean_text.isdigit() and len(clean_text) == 10:
        await do_search_num(update, ctx, clean_text)
    elif clean_text.isdigit() and len(clean_text) == 12:
        await do_search_aadhar(update, ctx, clean_text)
    elif clean_text.isdigit() and len(clean_text) < 15:
        await do_search_tg(update, ctx, clean_text)
    elif len(clean_text) == 10 and clean_text[:5].isalpha() and clean_text[5:9].isdigit():
        await do_search_pan(update, ctx, clean_text)
    elif len(clean_text) >= 6 and clean_text[:2].isalpha() and clean_text[2:4].isdigit():
        await do_search_vehicle(update, ctx, clean_text)

# ==================== SEARCH EXECUTORS ====================
async def do_search_num(update, ctx, num):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"🔍 **Searching Number** `{num}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "NUMBER", num)
    res = fetch_num(get_setting('num_api'), num)
    if not res and get_setting('num_api_2'):
        await msg.edit_text(f"🔍 **Deep Searching Number** `{num}`...\n⏳ Please wait...", parse_mode="Markdown")
        res = fetch_num(get_setting('num_api_2'), num)
    if not res: return await msg.edit_text("❌ **Data Not Found.**", parse_mode="Markdown")
    out = f"🕵️‍♂️ **DATA FOUND**\n**Number:** `{num}`\n\n"
    for i, r in enumerate(res['results'][:3], 1):
        out += f"👤 **Record {i}**\n▪️ **Name:** {r.get('name', 'N/A')}\n▪️ **Father:** {r.get('fathersName', 'N/A')}\n▪️ **Aadhar:** {r.get('aadharNumber', 'N/A')}\n▪️ **Address:** {r.get('address', 'N/A')}\n\n"
    out += f"💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_"
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

async def do_search_aadhar(update, ctx, num):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"🔍 **Searching Aadhar** `{num}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "AADHAR", num)
    res = fetch_num(get_setting('aadhar_api'), num)
    if not res: return await msg.edit_text("❌ **Data Not Found.**", parse_mode="Markdown")
    out = f"🕵️‍♂️ **AADHAR FOUND**\n\n"
    for i, r in enumerate(res['results'][:3], 1):
        out += f"👤 **Record {i}**\n▪️ **Name:** {r.get('name', 'N/A')}\n▪️ **Mobile:** {r.get('phoneNumber', 'N/A')}\n▪️ **Address:** {r.get('address', 'N/A')}\n\n"
    out += f"💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_"
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

async def do_search_tg(update, ctx, tid):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"✈️ **Searching TG ID** `{tid}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "TELEGRAM_ID", tid)
    res = fetch_tg(tid)
    if not res: return await msg.edit_text("❌ **Data Not Found.**", parse_mode="Markdown")

    out = f"✈️ **TG DATA FOUND**\n🆔 **TG ID:** `{tid}`\n\n"
    phones = res.get("phone") or res.get("phones") or []
    if not phones and "data" in res and isinstance(res["data"], list):
        phones = res["data"]
    if not phones and "number" in res:
        phones = [{"number": res.get("number"), "country_code": res.get("country_code", ""), "country": res.get("country", "")}]

    if phones:
        for p in phones[:5]:
            if isinstance(p, dict):
                cc = p.get("country_code", "")
                num = p.get("number", p.get("phone", ""))
                country = p.get("country", "")
                out += f"📱 `{cc}{num}`"
                if country: out += f" ({country})"
                out += "\n"
            else:
                out += f"📱 `{p}`\n"
    else:
        out += f"📄 **Raw Data:**\n`{str(res)[:400]}`\n"

    out += f"\n💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_"
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

async def do_search_vehicle(update, ctx, vnum):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"🚗 **Searching Vehicle** `{vnum}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "VEHICLE", vnum)
    res = fetch_vehicle(vnum)
    if not res:
        return await msg.edit_text("❌ **Data Not Found.**", parse_mode="Markdown")
    out = (f"🚗 **VEHICLE INFO**\n**Reg:** `{res.get('regNo', vnum)}`\n\n"
           f"👤 **Owner:** {res.get('owner', 'N/A')}\n"
           f"👨 **Father:** {res.get('ownerFatherName', 'N/A')}\n"
           f"🏭 **Maker:** {res.get('manufacturer', 'N/A')}\n"
           f"🚘 **Model:** {res.get('vehicle', 'N/A')} {res.get('variant', '')}\n"
           f"⛽ **Fuel:** {res.get('fuelType', 'N/A')}\n"
           f"🎨 **Color:** {res.get('color', 'N/A')}\n"
           f"🔢 **Chassis:** {res.get('chassis', 'N/A')}\n"
           f"⚙️ **Engine:** {res.get('engine', 'N/A')}\n"
           f"📅 **Reg Date:** {res.get('regDate', 'N/A')}\n"
           f"🏢 **RTO:** {res.get('regAuthority', 'N/A')}\n"
           f"🛡️ **Insurance:** {res.get('insuranceCompanyName', 'N/A')}\n"
           f"📄 **Policy:** {res.get('insurancePolicyNumber', 'N/A')}\n"
           f"⏳ **Insurance Upto:** {res.get('insuranceUpto', 'N/A')}\n"
           f"💨 **PUCC:** {res.get('puccNumber', 'N/A')} (valid {res.get('puccValidUpto', 'N/A')})\n"
           f"💰 **Financer:** {res.get('financerName', 'N/A')}\n"
           f"📍 **Address:** {res.get('presentAddress', 'N/A')}\n"
           f"🏷️ **Class:** {res.get('vehicleClass', 'N/A')}\n"
           f"🪑 **Seats:** {res.get('seatCapacity', 'N/A')}\n"
           f"🔋 **CC:** {res.get('cubicCapacity', 'N/A')}\n\n"
           f"💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_")
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

async def do_search_pan(update, ctx, pan):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"🪪 **Searching PAN** `{pan}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "PAN", pan)
    res = fetch_pan(pan)
    if not res: return await msg.edit_text("❌ **Data Not Found.**", parse_mode="Markdown")
    d = res.get("data", {})
    out = f"🪪 **PAN INFO**\n**PAN:** `{pan}`\n\n"
    if isinstance(d, dict):
        for k, v in list(d.items())[:15]:
            if v: out += f"▪️ **{k}:** {v}\n"
    out += f"\n💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_"
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

async def do_search_upi(update, ctx, upi_id):
    user_id = update.effective_user.id
    if get_user(user_id)[0] <= 0: return await send_no_credit_msg(update, ctx)
    msg = await update.message.reply_text(f"💳 **Checking UPI** `{upi_id}`...", parse_mode="Markdown")
    deduct_credit(user_id); log_search(user_id, "UPI", upi_id)
    res = fetch_upi(upi_id)
    if not res: return await msg.edit_text("❌ **Invalid VPA / Data Not Found.**", parse_mode="Markdown")
    rp = res.get("razorpay_details") or {}
    out = (f"💳 **UPI INFO**\n**UPI:** `{upi_id}`\n\n"
           f"👤 **Holder:** {res.get('account_holder', 'N/A')}\n"
           f"🏦 **Bank:** {res.get('bank_name', 'N/A')}\n"
           f"🏢 **IFSC:** `{res.get('ifsc', 'N/A')}`\n"
           f"📌 **Branch:** {rp.get('branch', 'N/A')}\n"
           f"📍 **City:** {rp.get('city', 'N/A')}\n"
           f"🗺️ **State:** {rp.get('state', 'N/A')}\n\n"
           f"💳 **Left:** {get_user(user_id)[0]}\n⏱️ _Auto-deletes in 30s_")
    await msg.edit_text(out, parse_mode="Markdown")
    asyncio.create_task(auto_delete_message(ctx, update.effective_chat.id, msg.message_id))

# ==================== BUTTON HANDLER ====================
async def button_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query; await query.answer()
    data = query.data; user_id = update.effective_user.id

    if data == "verify_join": await verify_join(update, ctx)
    elif data == "buy_credits":
        kb = [
            [InlineKeyboardButton("💎 10 CR - ₹30", callback_data="buy_10"), InlineKeyboardButton("💎 25 CR - ₹70", callback_data="buy_25")],
            [InlineKeyboardButton("💎 50 CR - ₹130", callback_data="buy_50"), InlineKeyboardButton("💎 100 CR - ₹250", callback_data="buy_100")],
            [InlineKeyboardButton("👑 Contact Owner", url=OWNER_TG_LINK)]
        ]
        await query.message.edit_text("🛒 **BUY CREDITS**\n\nSelect plan:", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
    elif data.startswith("api_"):
        api_type = data.split("_")[1]
        db_key = {"num": "num_api", "num_2": "num_api_2", "aadhar": "aadhar_api"}.get(api_type, "num_api")
        ctx.user_data['awaiting_api_url'] = db_key
        await query.message.reply_text(f"🔗 **Send new API URL for {api_type.upper()}:**\n\nExample: `https://api.example.com/search?q=`", reply_markup=get_cancel_keyboard(), parse_mode="Markdown")

async def post_init(application: Application):
    try:
        await application.bot.set_my_description(description=f"🔥 Welcome to Premium OSINT Bot!\n\nJoin our Support Group:\n{YOUR_GROUP_LINK}")
        await application.bot.set_my_short_description(short_description="Premium OSINT Bot")
    except: pass
    commands = [BotCommand("start", "🚀 Start the bot"), BotCommand("admin", "👑 Contact Admin")]
    try:
        await application.bot.set_my_commands(commands)
        await application.bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    except: pass

def main():
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("adminpanel", admin_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.Regex("^🟢 💎 ADD POINTS$"), admin_add_credits_start))
    app.add_handler(MessageHandler(filters.Regex("^🔴 ❌ REMOVE POINTS$"), admin_remove_credits_start))
    app.add_handler(MessageHandler(filters.Regex("^🔴 🚫 BAN USER$"), admin_ban_start))
    app.add_handler(MessageHandler(filters.Regex("^🟢 ✅ UNBAN USER$"), admin_unban_start))
    app.add_handler(MessageHandler(filters.Regex("^🟡 📣 BROADCAST$"), admin_broadcast_start))
    app.add_handler(MessageHandler(filters.Regex("^🔵 📊 STATS$"), admin_stats))
    app.add_handler(MessageHandler(filters.Regex("^🟣 📊 RECORDS$"), admin_records))
    app.add_handler(MessageHandler(filters.Regex("^⚙️ CHANGE API$"), admin_change_api))
    app.add_handler(MessageHandler(filters.Regex("^🔵 ⚙️ API STATUS$"), admin_api_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("[*] Ultimate Pro Max Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
