import sqlite3, threading, requests, urllib.parse, time, os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from flask import Flask, request

BOT_TOKEN = "9263175788:AAHeMh30X5OERyMgDKugAjVubgBPLEtipQs"
OWNER_ID = 8987587944
SECRET_CODE = "BTON2026"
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

def main_menu(bal):
    return ReplyKeyboardMarkup(
        [[KeyboardButton("🚀 Request Task")], [KeyboardButton(f"💰 Balance: {bal} | Withdraw")]],
        resize_keyboard=True, one_time_keyboard=False
    )

def send_owner_new_task(chat_id, username):
    requests.post(f"{BOT_API}/sendMessage", json={
        "chat_id": OWNER_ID,
        "text": f"🔔 New Task Request!\n\n👤 User: @{username} ({chat_id})\n\n👇 Tap below to send him link from inside bot:",
        "reply_markup": {"inline_keyboard": [[{"text": "📩 Send Link To Him", "callback_data": f"sendlink_{chat_id}"}]]}
    })

def start_next_task():
    queue = db.execute("SELECT * FROM queue").fetchall()
    if not queue:
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": OWNER_ID, "text": "📭 Queue is empty.\nWaiting for new requests... 👀"})
        return
    nxt = queue[0]
    send_owner_new_task(nxt[0], nxt[1])
    requests.post(f"{BOT_API}/sendMessage", json={"chat_id": nxt[0], "text": "🚀 Your task is starting now...\nOwner will send you link... ⏳"})

def send_owner_confirm(chat_id, username):
    requests.post(f"{BOT_API}/sendMessage", json={
        "chat_id": OWNER_ID,
        "text": f"✅ Link sent to @{username} ({chat_id})\n\n🤔 Did he complete it?",
        "reply_markup": {"inline_keyboard": [
            [{"text": "✅ CONFIRM +100 - Start Next ➡️", "callback_data": f"confirm_{chat_id}"}],
            [{"text": "❌ CANCEL Him - Start Next ➡️", "callback_data": f"cancel_{chat_id}"}]
        ]}
    })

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
        await update.message.reply_text("🚫 Access Denied.\n\nThis bot is private. 🔒\nYou can only join with the owner's private link.")
        return
    bal = get_balance(chat_id)
    await update.message.reply_text(f"👋 Welcome @{username}!\n\n💰 Balance: {bal}\n\n🚀 Tap Request to get task.\n✅ After owner confirms, you get +100.", reply_markup=main_menu(bal))

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.from_user.id
    data = query.data

    if data.startswith("sendlink_"):
        if chat_id != OWNER_ID:
            await query.answer("Only owner")
            return
        target_id = int(data.split("_")[1])
        user_state[OWNER_ID] = f"await_link_{target_id}"
        await query.edit_message_text(f"📩 Now paste the link you want to send to this person.\n\n✍️ Just paste it here in bot, bot will forward it to him. 🚀")
        await query.answer("Paste link now")
        return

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
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": target_id, "text": f"🎉 Owner confirmed!\n\n✅ You got +100.\n💰 Your new balance: {new_bal}", "reply_markup": {"keyboard": [[{"text": "🚀 Request Task"}], [{"text": f"💰 Balance: {new_bal} | Withdraw"}]], "resize_keyboard": True}})
        await query.answer("Confirmed +100")
        await query.edit_message_text(f"✅ CONFIRMED for @{target_name} (+100) 🎉\nStarting next task... ➡️")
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
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": target_id, "text": "❌ Your task was cancelled by owner.\nYou got 0. 😔\nYou can request again. 🔄", "reply_markup": {"keyboard": [[{"text": "🚀 Request Task"}], [{"text": f"💰 Balance: {get_balance(target_id)} | Withdraw"}]], "resize_keyboard": True}})
        await query.answer("Cancelled")
        await query.edit_message_text(f"❌ CANCELLED @{target_name} (0)\nStarting next task... ➡️")
        start_next_task()
        return

    if data.startswith("paid_"):
        if chat_id != OWNER_ID:
            await query.answer("Only owner")
            return
        wid = data.split("_")[1]
        row = db.execute("SELECT chat_id, username, number, amount, status FROM withdraws WHERE id=?", (wid,)).fetchone()
        if not row:
            await query.answer("Not found")
            return
        if row[4] == "paid":
            await query.answer("Already paid")
            return
        w_chat_id, w_username, w_number, w_amount = row[0], row[1], row[2], row[3]
        bal = get_balance(w_chat_id)
        if w_amount > bal:
            await query.answer("Balance too low now")
            return
        new_bal = bal - w_amount
        db.execute("UPDATE users SET balance=? WHERE chat_id=?", (new_bal, w_chat_id))
        db.execute("UPDATE withdraws SET status='paid' WHERE id=?", (wid,))
        db.commit()
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": w_chat_id, "text": f"💸 Withdraw successful! 🎉\n\n💰 Amount: {w_amount}\n📱 Number: {w_number}\n🆔 Withdraw ID: {wid}\n💰 Remaining Balance: {new_bal}", "reply_markup": {"keyboard": [[{"text": "🚀 Request Task"}], [{"text": f"💰 Balance: {new_bal} | Withdraw"}]], "resize_keyboard": True}})
        await query.edit_message_text(f"✅ Withdraw #{wid} CONFIRMED PAID 💸\n\n👤 User: @{w_username}\n💰 Amount: {w_amount}\n📱 Number: {w_number}\n💰 Remaining: {new_bal}")
        return

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.first_name
    text = update.message.text.strip()
    bal = get_balance(chat_id)

    # OWNER SENDING LINK FROM INSIDE BOT
    if chat_id == OWNER_ID:
        state = user_state.get(OWNER_ID, "")
        if isinstance(state, str) and state.startswith("await_link_"):
            target_id = int(state.split("_")[2])
            row = db.execute("SELECT username FROM users WHERE chat_id=?", (target_id,)).fetchone()
            target_name = row[0] if row else "user"
            user_state.pop(OWNER_ID, None)
            requests.post(f"{BOT_API}/sendMessage", json={"chat_id": target_id, "text": f"🔗 Your Task Link:\n\n{text}\n\n✅ Complete it, then wait for owner to confirm to get +100. 🎉", "reply_markup": {"keyboard": [[{"text": "🚀 Request Task"}], [{"text": f"💰 Balance: {get_balance(target_id)} | Withdraw"}]], "resize_keyboard": True}})
            await update.message.reply_text(f"✅ Link sent to @{target_name} from bot. 📩")
            send_owner_confirm(target_id, target_name)
            return

    if text == "🚀 Request Task":
        if chat_id not in ALLOWED_USERS and chat_id != OWNER_ID:
            await update.message.reply_text("🚫 You need the private link", reply_markup=main_menu(bal))
            return
        queue = db.execute("SELECT * FROM queue").fetchall()
        for q in queue:
            if q[0] == chat_id:
                await update.message.reply_text(f"⏳ Already in queue! Position: {queue.index(q)+1}", reply_markup=main_menu(bal))
                return
        db.execute("INSERT INTO queue VALUES (?, ?)", (chat_id, username))
        db.commit()
        queue = db.execute("SELECT * FROM queue").fetchall()
        if len(queue) == 1:
            await update.message.reply_text("🚀 Your task is starting now... Owner will send you link... ⏳", reply_markup=main_menu(bal))
            send_owner_new_task(chat_id, username)
        else:
            await update.message.reply_text(f"⏳ You are #{len(queue)} in queue. Please wait... 🙏", reply_markup=main_menu(bal))
        return

    if text.startswith("💰 Balance:"):
        if chat_id not in ALLOWED_USERS and chat_id != OWNER_ID:
            await update.message.reply_text("🚫 You need the private link", reply_markup=main_menu(bal))
            return
        if bal < 100:
            await update.message.reply_text(f"💰 Balance too low. You have {bal}, need at least 100 😔", reply_markup=main_menu(bal))
            return
        user_state[chat_id] = "await_number"
        await update.message.reply_text(f"💸 Withdraw\n💰 Your balance: {bal}\n\n📱 Enter your number (e.g. 078xxxxxxx):", reply_markup=main_menu(bal))
        return

    state = user_state.get(chat_id)
    if state is None:
        return
    if state == "await_number":
        if len(text) < 9:
            await update.message.reply_text("⚠️ Please enter a valid number, e.g. 078xxxxxxx", reply_markup=main_menu(bal))
            return
        temp_data[chat_id] = {"number": text}
        user_state[chat_id] = "await_amount"
        await update.message.reply_text(f"✅ Number saved: {text}\n\n💰 Now enter amount to withdraw (your balance: {bal}):", reply_markup=main_menu(bal))
        return
    if state == "await_amount":
        try:
            amount = int(text)
        except:
            await update.message.reply_text("⚠️ Please enter a number only, e.g. 500", reply_markup=main_menu(bal))
            return
        if amount > bal or amount < 100:
            await update.message.reply_text(f"⚠️ Invalid amount. Your balance: {bal}, Min: 100", reply_markup=main_menu(bal))
            return
        number = temp_data[chat_id]["number"]
        db.execute("INSERT INTO withdraws (chat_id, username, number, amount) VALUES (?, ?, ?, ?)", (chat_id, username, number, amount))
        db.commit()
        wid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        user_state.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        # ALL IN BOT - NO WHATSAPP
        await update.message.reply_text(f"✅ Withdraw request sent! 🎉\n\n📱 Number: {number}\n💰 Amount: {amount}\n🆔 Withdraw ID: {wid}\n💰 Balance: {bal} (will go down after owner confirms)\n\n⏳ Wait for owner to pay you in bot...", reply_markup=main_menu(bal))
        requests.post(f"{BOT_API}/sendMessage", json={"chat_id": OWNER_ID, "text": f"💸 WITHDRAW #{wid} WAITING FOR YOUR CONFIRM ⏳\n\n👤 User: @{username} ({chat_id})\n📱 Number: {number}\n💰 Amount: {amount}\n💰 Balance before: {bal}\n\nPay him on MoMo, then tap below:", "reply_markup": {"inline_keyboard": [[{"text": "✅ Confirm Withdraw Paid 💸", "callback_data": f"paid_{wid}"}]]}})
        return

app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is alive"

@app.route("/ping")
def ping():
    return "OK - Bot awake"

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
