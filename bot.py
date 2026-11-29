import os
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")
    def log_message(self, *args):
        pass

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

TOKEN = os.environ.get("TOKEN") or "9263175788:AAEpjhIejWuvNSZr_2r4NtiTZJrRlbiKbjY"
BOT_USERNAME = os.environ.get("BOT_USERNAME", "korarwana_bot")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8987587944"))

WHATSAPP_NUMBER = "0735966886"
WHATSAPP_LINK = "https://wa.me/250735966886"

MESSAGE_BURI_SAHA = """Ushaka gutangira gukorera amafaranga, banza wandikire iyi nimero kuri WhatsApp:

0735966886

Gukorera amafaranga bisaba ko uba uri umu agent ubarura ama sim card, cyangwa ukaba uzi umu agent watumira."""

ADMIN_AVAILABLE = True
ADMIN_RETURN_TIME = "14:00"
DATA_FILE = "data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"balances": {}, "names": {}, "referrals": {}, "pending_link": {}, "pending_withdraw": {}}

def save_data():
    data = {"balances": user_balances, "names": user_names, "referrals": user_referrers, "pending_link": pending_link, "pending_withdraw": pending_withdraw}
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

_saved = load_data()
user_balances = {int(k): v for k, v in _saved.get("balances", {}).items()}
user_names = {int(k): v for k, v in _saved.get("names", {}).items()}
user_referrers = {int(k): int(v) for k, v in _saved.get("referrals", {}).items() if v is not None}
pending_link = {int(k): v for k, v in _saved.get("pending_link", {}).items()}
pending_withdraw = {int(k): v for k, v in _saved.get("pending_withdraw", {}).items()}

waiting_reply = {}
waiting_link_for = {}
waiting_withdraw_amount = {}
waiting_withdraw_number = {}
waiting_broadcast = {}

def get_balance(user_id):
    return user_balances.get(user_id, 0)

def add_money(user_id, amount):
    user_balances[user_id] = get_balance(user_id) + amount
    save_data()
    return user_balances[user_id]

async def ohereza_buri_saha(context):
    for user_id in list(user_names.keys()):
        try:
            await context.bot.send_message(chat_id=user_id, text=MESSAGE_BURI_SAHA)
        except:
            pass

def get_admin_status():
    if ADMIN_AVAILABLE:
        return "🟢 ADMIN ARIHO UBU\nYohereza link vuba. Kanda Tangira Gukora ubu."
    else:
        return f"🔴 ADMIN NTAHARI UBU\nAzagaruka: Saa {ADMIN_RETURN_TIME}\nSubiza nyuma y'icyo gihe, cyangwa wandikire kuri WhatsApp: {WHATSAPP_NUMBER}"

WELCOME_TEXT = """
👋 Murakaza neza!

Iyi bot igenewe umuntu wese ushaka gukorera amafaranga akaba afite telephone nshyashya itarafungurwaho email nyinshi cyangwa akaba afite sim card nshyashya.

Uko bikorwa:
Shyira sim card nshyashya muri telephone, fungura link uhabwa, verifying, nyuma garuka wemeze ko wakoze ibisabwa, tegereza uhabwe amafaranga yawe.

Uko gukorera amafaranga: Fungura link muri telephone irimo sim card nshyashya.

Niba uri umu agent muri iyi bot wayikoreraho amafaranga 100 kuri buri sim card ubaruye.

Kandi watumira umuntu ukinjiza 20 kuri buri sim imwe akoreye.

Aba agent bakorera amafaranga menshi.

Wemerewe kubikuza kuri Airtel cyangwa MTN.
"""

def get_main_menu():
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("🚀 Tangira Gukora")],
            [KeyboardButton("💰 Amafaranga Yanjye"), KeyboardButton("🤝 Tumira Inshuti")],
            [KeyboardButton("💸 Kubikuza"), KeyboardButton("❓ Ubufasha")],
            [KeyboardButton("🕐 Admin Ariho?")]
        ],
        resize_keyboard=True, one_time_keyboard=False, is_persistent=True
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_names[user.id] = user.first_name
    save_data()
    if context.args:
        try:
            referrer_id = int(context.args[0])
            if referrer_id != user.id and user.id not in user_referrers:
                user_referrers[user.id] = referrer_id
                save_data()
                try:
                    await context.bot.send_message(chat_id=referrer_id, text=f"🎉 {user.first_name} yinjiye akoresheje link yawe!\nUzabona +20 Rwf igihe azaba akoze akazi ke.")
                except: pass
        except: pass
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔔 UMUNTU MUSHYA!\n\n👤 {user.first_name}\n🆔 ID: {user.id}\n📱 @{user.username}")
    except: pass
    await update.message.reply_text(f"Muraho {user.first_name} 👋\n\n" + WELCOME_TEXT + f"\n\n{get_admin_status()}\n\n👇 MENU IRI HASI AHO:", reply_markup=get_main_menu())

async def ndahari_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global ADMIN_AVAILABLE
    if update.effective_user.id != ADMIN_ID: return
    ADMIN_AVAILABLE = True
    await update.message.reply_text("✅ Sawa! Ubu bot igaragaza ko URIHO.")

async def ntahari_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global ADMIN_AVAILABLE, ADMIN_RETURN_TIME
    if update.effective_user.id != ADMIN_ID: return
    if context.args:
        ADMIN_RETURN_TIME = context.args[0]
    ADMIN_AVAILABLE = False
    await update.message.reply_text(f"✅ Sawa! Ubu bot igaragaza ko NTAHARI. Uzagaruka saa {ADMIN_RETURN_TIME}.")

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if context.args:
        msg = " ".join(context.args)
        sent = 0
        for user_id in list(user_names.keys()):
            try:
                await context.bot.send_message(chat_id=user_id, text=msg)
                sent += 1
            except:
                pass
        await update.message.reply_text(f"✅ Byageze kuri: {sent}")
        return
    waiting_broadcast[ADMIN_ID] = True
    await update.message.reply_text("✍️ Andika ubutumwa ushaka kohereza kuri BOSE ubu:")

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data
    if data == "cancel_link":
        if user.id in pending_link:
            pending_link.pop(user.id)
            save_data()
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"❌ {user.first_name} ({user.id}) YACANCELIZE GUSABA LINK.")
            await query.message.reply_text("✅ Gusaba link kwawe kwacancelizwe. Ubu ushobora gusaba indi.", reply_markup=get_main_menu())
        return
    if data == "check_withdraw":
        if user.id not in pending_withdraw:
            await query.message.reply_text("Nta kubikuza usabye ubu.", reply_markup=get_main_menu())
            return
        info = pending_withdraw[user.id]
        kb = [[InlineKeyboardButton("✅ EMEZA - WOHEREJE", callback_data=f"approve_wd_{user.id}"), InlineKeyboardButton("❌ OYA", callback_data=f"reject_wd_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔍 {user.first_name} (@{user.username} | {user.id}) YAKANZE CHECKING!\n\n💸 Asabye kubikuza: {info['amount']} Rwf\n📱 Numero: {info['number']}\n💰 Balance ye: {get_balance(user.id)} Rwf\n\nUramwemeza?", reply_markup=InlineKeyboardMarkup(kb))
        await query.message.reply_text("Sawa! Wohereje Checking. Tegereza Admin akugenzure. ⏳", reply_markup=get_main_menu())
        return
    if data == "cancel_withdraw":
        if user.id in pending_withdraw:
            info = pending_withdraw.pop(user.id)
            save_data()
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"❌ {user.first_name} ({user.id}) YACANCELIZE KUBIKUZA kwe kwa {info['amount']} Rwf.")
            await query.message.reply_text("✅ Kubikuza kwawe kwacancelizwe. Ubu ushobora gusaba ikindi.", reply_markup=get_main_menu())
        return
    if data == "check_done":
        keyboard = [[InlineKeyboardButton("✅ EMEZA +100 Rwf", callback_data=f"approve_work_{user.id}")],[InlineKeyboardButton("❌ OYA", callback_data=f"reject_work_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔍 {user.first_name} (@{user.username} | {user.id}) AVUZE KO YAKOZE!\nBalance ye: {get_balance(user.id)} Rwf", reply_markup=InlineKeyboardMarkup(keyboard))
        await query.message.reply_text("Sawa! Wohereje ko wakoze. Tegereza Admin akugenzure. ⏳", reply_markup=get_main_menu())
        return
    if user.id != ADMIN_ID: return
    if data.startswith("approve_wd_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_withdraw:
            info = pending_withdraw.pop(target_id)
            save_data()
            user_balances[target_id] = get_balance(target_id) - info['amount']
            save_data()
            await context.bot.send_message(chat_id=target_id, text=f"🎉 KUBIKUZA KWEMEJWE!\n\n💸 Woherejwe: {info['amount']} Rwf\n📱 Kuri: {info['number']}\n💰 Balance isigaye: {get_balance(target_id)} Rwf", reply_markup=get_main_menu())
            await query.message.reply_text(f"✅ Wemeje kubikuza kwa {target_id}: {info['amount']} Rwf")
        return
    if data.startswith("reject_wd_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_withdraw:
            info = pending_withdraw.pop(target_id)
            save_data()
            await context.bot.send_message(chat_id=target_id, text=f"❌ Kubikuza kwawe kwa {info['amount']} Rwf ntikwemejwe. Ongera ugerageze cyangwa ubaze Admin.", reply_markup=get_main_menu())
            await query.message.reply_text(f"❌ Wanze kubikuza kwa {target_id}")
        return
    if data.startswith("write_link_"):
        target_id = int(data.split("_")[2])
        waiting_link_for[ADMIN_ID] = target_id
        await query.message.reply_text(f"✍️ Sawa! Andika LINK ushaka kohereza kuri {target_id} ubu:")
        return
    if data.startswith("approve_work_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_link:
            pending_link.pop(target_id)
            save_data()
        new_balance = add_money(target_id, 100)
        name = user_names.get(target_id, "Umuntu")
        await context.bot.send_message(chat_id=target_id, text=f"🎉 CONGRATS {name}!\n\n✅ Wakorewe neza!\n💰 Wabonye: +100 Rwf\n💰 Balance yawe ubu: {new_balance} Rwf\n\nUbu ushobora gusaba indi link niba ushaka.", reply_markup=get_main_menu())
        referrer_id = user_referrers.get(target
