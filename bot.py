import sqlite3, threading, requests, urllib.parse, time, os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from flask import Flask, request

BOT_TOKEN = "9263175788:AAHeMh30X5OERyMgDKugAjVubgBPLEtipQs"
WORKER_ID = 8987587944
OWNER_ID = 8987587944
SECRET_CODE = "BTON2026"
OWNER_WHATSAPP = "250735966886"
RENDER_URL = "https://korarwanda.onrender.com"
BOT_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

db = sqlite3.connect("queue.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS queue (chat_id INTEGER, username TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS users (chat_id INTEGER PRIMARY KEY, username TEXT, balance INTEGER DEFAULT 0)")
db.execute("CREATE TABLE IF NOT EXISTS withdraws (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER, username TEXT, number TEXT, amount INTEGER, status TEXT DEFAULT 'pending')")
db.execute("CREATE TABLE IF NOT EXISTS allowed (chat_id INTEGER PRIMARY KEY)")
db.commit()
ALLOWED_USERS = set([r[0] for r in db.execute("SELECT chat_id FROM allowed").fetchall()])
user_state = {}
temp_data = {}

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
    await update.message.reply_text(f"Welcome @{username}!\n\nBalance: {bal}\n\nTap Request to get task.\nAfter owner confirms, you get +100.", reply_markup=InlineKeyboardMarkup(keyboard))

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.from_user.id
    username = query.from_user.username or query.from_user.first_name
    data = query.data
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
    if data.startswith("cancel_"):
        if chat_id != OWNER_ID:
            await query.answer("Only owner can cancel")
            return
        target_id = int(data.split("_")[1])
        row = db.execute("SELECT username FROM users WHERE chat_id=?", (target_id,)).fetchone()
        target_name = row[0] if row else "user"
        db.execute("DELETE FROM queue WHERE chat_id=?", (target_id,))
        db.commit()
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": target_id, "text": "❌ Your task was cancelled by owner.\nYou got 0. You can request again."})
        await query.answer("Cancelled ❌")
        await query.edit_message_text(f"❌ CANCELLED @{target_name} (0)\nStarting next task...")
        start_next_task()
        return
    if data.startswith("paid_"):
        if chat_id != OWNER_ID:
            await query.answer("Only owner")
            return
        wid = data.split("_")[1]
        db.execute("UPDATE withdraws SET status='paid' WHERE id=?", (wid,))
        db.commit()
        row = db.execute("SELECT chat_id, amount FROM withdraws WHERE id=?", (wid,)).fetchone()
        if row:
            requests.post(f"{BOT_API}/sendMessage", json={"chat_id": row[0], "text": f"✅ Your withdraw of {row[1]} has been PAID! Check your account."})
        await query.edit_message_text(f"Withdraw #{wid} marked as PAID ✅")
        return
    if chat_id not in ALLOWED_USERS and chat_id != OWNER_ID:
        await query.answer("⛔ You need the private link")
        return
    if data == "request":
        queue = db.execute("SELECT * FROM queue").fetchall()
        for q in queue:
            if q[0] == chat_id:
                await query.answer(f"Already in queue! Position: {queue.index(q)+1}")
                return
        db.execute("INSERT INTO queue VALUES (?, ?)", (chat_id, username))
        db.commit()
        queue = db.execute("SELECT * FROM queue").fetchall()
        if len(queue) == 1:
            await query.answer("Starting now ✅")
            await query.message.reply_text("Your task is starting now... ⏳")
            send_start_to_worker(chat_id, username)
        else:
            await query.answer(f"You are #{len(queue)} in queue")
            await query.message.reply_text(f"You are #{len(queue)} in queue. Please wait...")
        return
    if data == "withdraw":
        bal = get_balance(chat_id)
        if bal < 100:
            await query.answer(f"Balance too low. You have {bal}, need at least 100")
            return
        user_state[chat_id] = "await_number"
        await query.message.reply_text(f"💰 Withdraw\nYour balance: {bal}\n\nEnter your number (e.g. 078xxxxxxx):")
        return

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.first_name
    text = update.message.text.strip()
    state = user_state.get(chat_id)
    if state is None:
        return
    if state == "await_number":
        if len(text) < 9:
            await update.message.reply_text("Please enter a valid number, e.g. 078xxxxxxx")
            return
        temp_data[chat_id] = {"number": text}
        user_state[chat_id] = "await_amount"
        await update.message.reply_text(f"Number saved: {text}\n\nNow enter amount to withdraw (your balance: {get_balance(chat_id)}):")
        return
    if state == "await_amount":
        try:
            amount = int(text)
        except:
            await update.message.reply_text("Please enter a number only, e.g. 500")
            return
        bal = get_balance(chat_id)
        if amount > bal or amount < 100:
            await update.message.reply_text(f"Invalid amount. Your balance: {bal}, Min: 100")
            return
        number = temp_data[chat_id]["number"]
        db.execute("UPDATE users SET balance=? WHERE chat_id=?", (bal - amount, chat_id))
        db.execute("INSERT INTO withdraws (chat_id, username, number, amount) VALUES (?, ?, ?, ?)", (chat_id, username, number, amount))
        db.commit()
        wid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        user_state.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        wa_text = f"Hello, I want to withdraw\n\nUsername: @{username}\nMy Number: {number}\nAmount: {amount}\nWithdraw ID: {wid}\nRemaining Balance: {bal - amount}"
        wa_link = f"https://wa.me/{OWNER_WHATSAPP}?text={urllib.parse.quote(wa_text)}"
        keyboard = [[InlineKeyboardButton("📲 Send Withdraw on WhatsApp", url=wa_link)]]
        await update.message.reply_text(f"✅ Withdraw ready!\n\nNumber: {number}\nAmount: {amount}\nRemaining: {bal - amount}\n\nTap below to send it to owner on WhatsApp 0735966886:", reply_markup=InlineKeyboardMarkup(keyboard))
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": OWNER_ID, "text": f"🔔 WITHDRAW #{wid} WAITING\n\nUser: @{username} ({chat_id})\nNumber: {number}\nAmount: {amount}\nHe will send you on WhatsApp 0735966886.\n\nAfter you pay him on MoMo, tap Paid:", "reply_markup": {"inline_keyboard": [[{"text": "✅ Mark as Paid", "callback_data": f"paid_{wid}"}]]}})
        return

app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is alive ✅"

@app.route("/ping")
def ping():
    return "OK - Bot awake"

@app.route("/result", methods=["GET", "POST"])
def result_http():
    chat_id = request.args.get("chat_id") or request.form.get("chat_id")
    text = request.args.get("text") or request.form.get("text") or "Here is your result"
    if not chat_id:
        return "No chat_id"
    chat_id = int(chat_id)
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": chat_id, "text": f"✅ Your Task Result:\n\n{text}\n\nWait for owner to confirm to get your +100."})
    row = db.execute("SELECT username FROM users WHERE chat_id=?", (chat_id,)).fetchone()
    uname = row[0] if row else "user"
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": OWNER_ID, "text": f"✅ Task finished for @{uname} ({chat_id})\n\nResult sent to him.\n\nWhat do you want to do?", "reply_markup": {"inline_keyboard": [[{"text": "✅ CONFIRM +100 - Start Next", "callback_data": f"confirm_{chat_id}"}], [{"text": "❌ CANCEL Him - Start Next", "callback_data": f"cancel_{chat_id}"}]]}})
    return "OK"
@app.route("/task")
def task_http():
    text = request.args.get("text") or "Here is your result"
    queue = db.execute("SELECT * FROM queue").fetchall()
    if not queue:
        return "No one in queue"
    chat_id = queue[0][0]
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": chat_id, "text": f"Your Task Result:\n\n{text}\n\nWait for owner to confirm to get your +100."})
    return "OK"
@app.route("/confirm")
def confirm_http():
    queue = db.execute("SELECT * FROM queue").fetchall()
    if not queue:
        return "No one in queue"
    chat_id = queue[0][0]
    try:
        db.execute("UPDATE users SET balance = balance + 100 WHERE chat_id = ?", (chat_id,))
    except:
        db.execute("UPDATE users SET balance = balance + 100 WHERE id = ?", (chat_id,))
    db.execute("DELETE FROM queue WHERE chat_id = ? OR id = ?", (chat_id, chat_id))
    db.commit()
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": chat_id, "text": "✅ Confirmed by owner!\n\n+100 added to your balance."})
    return "Confirmed +100"
@app.route("/reset")
def reset_http():
    db.execute("DELETE FROM queue"); db.execute("DELETE FROM users"); db.execute("DELETE FROM withdraws"); db.execute("DELETE FROM allowed"); db.commit()
    ALLOWED_USERS.clear()
    user_state.clear()
    temp_data.clear()
    return "All cleared - Fresh!"

def run_flask():
    app.run(host="0.0.0.0", port=10000)

def keep_alive():
    base = os.environ.get("RENDER_EXTERNAL_URL", RENDER_URL).rstrip("/")
    url = f"{base}/ping"
    while True:
        try:
            requests.get(url, timeout=10)
            print(f"Self-ping OK -> {url}")
        except Exception as e:
            print("Ping failed:", e)
        time.sleep(240)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    threading.Thread(target=keep_alive, daemon=True).start()
    app_bot = Application.builder().token(BOT_TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CallbackQueryHandler(on_button))
    app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app_bot.run_polling()
