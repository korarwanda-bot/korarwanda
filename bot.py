import sqlite3, threading, requests, urllib.parse, time, os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from flask import Flask, request

# ===== YOUR SETTINGS - CHANGE ONLY HERE =====
BOT_TOKEN = "9263175788:AAHeMh30X5OERyMgDKugAjVubgBPLEtipQs"  # From @BotFather /revoke
WORKER_ID = 8987587944  # You - receives START TASK
OWNER_ID = 8987587944   # You - receives Confirm / Cancel / Paid
SECRET_CODE = "BTON2026"  # Private link secret
OWNER_WHATSAPP = "250735966886"  # Your number 0735966886
# Your private link: https://t.me/YOUR_BOT_USERNAME?start=BTON2026
# Your Render URL: https://YOUR-APP-NAME.onrender.com  <- PUT YOURS HERE FOR SELF-PING
RENDER_URL = "https://YOUR-APP-NAME.onrender.com"
# =============================================

BOT_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

# ===== DATABASE =====
db = sqlite3.connect("queue.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS queue (chat_id INTEGER, username TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS users (chat_id INTEGER PRIMARY KEY, username TEXT, balance INTEGER DEFAULT 0)")
db.execute("CREATE TABLE IF NOT EXISTS withdraws (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, username TEXT, number TEXT, amount INTEGER, status TEXT DEFAULT 'pending')")
db.execute("CREATE TABLE IF NOT EXISTS allowed (chat_id INTEGER PRIMARY KEY)")
db.commit()

ALLOWED_USERS = set([r[0] for r in db.execute("SELECT chat_id FROM allowed").fetchall()])

# ===== SAFE STATES - Withdraw only, separated from Task =====
user_state = {}  # chat_id -> "await_number" / "await_amount"
temp_data = {}   # chat_id -> {"number": "..."}

def ensure_user(chat_id, username):
    db.execute("INSERT OR IGNORE INTO users (chat_id, username, balance) VALUES (?, ?, 0)", (chat_id, username))
    db.commit()

def get_balance(chat_id):
    row = db.execute("SELECT balance FROM users WHERE chat_id=?", (chat_id,)).fetchone()
    return row[0] if row else 0

def send_start_to_worker(chat_id, username):
    text = f"START TASK\nChat ID: {chat_id}\nUser: {username}"
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": WORKER_ID, "text": text})

def start_next_task():
    queue = db.execute("SELECT * FROM queue").fetchall()
    if not queue:
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": OWNER_ID, "text": "✅ Queue is empty. Waiting for new requests..."})
        return
    nxt = queue[0]
    send_start_to_worker(nxt[0], nxt[1])
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": nxt[0], "text": "Your task is starting now... ⏳"})

# ===== /start - PRIVATE LINK ONLY =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.first_name
    args = context.args

    if args and args[0] == SECRET_CODE:
        ALLOWED_USERS.add(chat_id)
        db.execute("INSERT OR IGNORE INTO allowed VALUES (?)", (chat_id,))
        db.commit()
        ensure_user(chat_id, username)
    elif chat_id in ALLOWED_USERS or chat_id == OWNER_ID:
        ensure_user(chat_id, username)
    else:
        await update.message.reply_text("⛔ Access Denied.\n\nThis bot is private.\nYou can only join with the owner's private link.")
        return

    bal = get_balance(chat_id)
    keyboard = [
        [InlineKeyboardButton("🔥 Request Task", callback_data="request")],
        [InlineKeyboardButton(f"💰 Balance: {bal} | Withdraw", callback_data="withdraw")],
    ]
    await update.message.reply_text(
        f"Welcome @{username}!\n\nBalance: {bal}\n\nTap Request to get task.\nAfter owner confirms, you get +100.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== BUTTONS - Task and Withdraw are separate =====
async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.from_user.id
    username = query.from_user.username or query.from_user.first_name
    data = query.data

    # --- OWNER ONLY: CONFIRM ---
    if data.startswith("confirm_"):
        if chat_id != OWNER_ID:
            await query.answer("Only owner can confirm")
            return
        target_id = int(data.split("_")[1])
        row = db.execute("SELECT username FROM users WHERE chat_id=?", (target_id,)).fetchone()
        target_name = row[0] if row else "user"
        bal = get_balance(target_id)
        new_bal = bal + 100
        db.execute("UPDATE users SET balance=? WHERE chat_id=?", (new_bal, target_id))
        db.execute("DELETE FROM queue WHERE chat_id=?", (target_id,))
        db.commit()
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": target_id, "text": f"✅ Owner confirmed!\nYou got +100.\nYour new balance: {new_bal}"})
        await query.answer("Confirmed +100 ✅")
        await query.edit_message_text(f"✅ CONFIRMED for @{target_name} (+100)\nStarting next task...")
        start_next_task()
        return

    # --- OWNER ONLY: CANCEL ---
    if data.startswith("
