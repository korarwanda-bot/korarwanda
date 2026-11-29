import os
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
TOKEN = "9263175788:AAEpjhIejWuvNSZr_2r4NtiTZJrRlbiKbjY"
BOT_USERNAME = "korarwana_bot"
ADMIN_ID = 8987587944
WHATSAPP_NUMBER = "0735966886"
WHATSAPP_LINK = "https://wa.me/250735966886"
ADMIN_AVAILABLE = True
ADMIN_RETURN_TIME = "14:00"
waiting_reply = {}
waiting_link_for = {}
user_balances = {}
user_names = {}
user_referrers = {}
pending_withdraw = {}
waiting_withdraw_amount = {}
waiting_withdraw_number = {}
pending_link = {}

def get_balance(user_id):
    return user_balances.get(user_id, 0)
def add_money(user_id, amount):
    user_balances[user_id] = get_balance(user_id) + amount
    return user_balances[user_id]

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

Niba uri umu agent muri iyi bot wayikoreraho amafaranga 200 kuri buri sim card ubaruye.

Kandi watumira umuntu ukinjiza 40 kuri buri sim imwe akoreye.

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
        resize_keyboard=True
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_names[user.id] = user.first_name
    # --- KUBIKA UWATUMIYE ---
    if context.args:
        try:
            r = int(context.args[0])
            if r != user.id and user.id not in user_referrers:
                user_referrers[user.id] = r
                try:
                    await context.bot.send_message(chat_id=r, text=f"🎉 {user.first_name} yinjiye akoresheje link yawe!\nUzabona +20 Rwf igihe azaba akoze akazi ke.")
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

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data
    if data == "cancel_link":
        if user.id in pending_link:
            pending_link.pop(user.id)
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"❌ {user.first_name} ({user.id}) YACANCELIZE GUSABA LINK.")
            await query.message.reply_text("✅ Gusaba link kwawe kwacancelizwe.", reply_markup=get_main_menu())
        return
    if data == "check_withdraw":
        if user.id not in pending_withdraw:
            await query.message.reply_text("Nta kubikuza usabye ubu.", reply_markup=get_main_menu())
            return
        info = pending_withdraw[user.id]
        kb = [[InlineKeyboardButton("✅ EMEZA - WOHEREJE", callback_data=f"approve_wd_{user.id}"), InlineKeyboardButton("❌ OYA", callback_data=f"reject_wd_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔍 {user.first_name} YAKANZE CHECKING!\n\n💸 {info['amount']} Rwf\n📱 {info['number']}\n💰 Balance: {get_balance(user.id)} Rwf", reply_markup=InlineKeyboardMarkup(kb))
        await query.message.reply_text("Sawa! Wohereje Checking. Tegereza Admin. ⏳", reply_markup=get_main_menu())
        return
    if data == "cancel_withdraw":
        if user.id in pending_withdraw:
            info = pending_withdraw.pop(user.id)
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"❌ {user.first_name} YACANCELIZE KUBIKUZA {info['amount']} Rwf.")
            await query.message.reply_text("✅ Kubikuza kwacancelizwe.", reply_markup=get_main_menu())
        return
    if data == "check_done":
        keyboard = [[InlineKeyboardButton("✅ EMEZA +100 Rwf", callback_data=f"approve_work_{user.id}")],[InlineKeyboardButton("❌ OYA", callback_data=f"reject_work_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔍 {user.first_name} (@{user.username} | {user.id}) AVUZE KO YAKOZE!\nBalance: {get_balance(user.id)} Rwf", reply_markup=InlineKeyboardMarkup(keyboard))
        await query.message.reply_text("Sawa! Wohereje ko wakoze. Tegereza Admin. ⏳", reply_markup=get_main_menu())
        return
    if user.id != ADMIN_ID: return
    if data.startswith("approve_wd_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_withdraw:
            info = pending_withdraw.pop(target_id)
            user_balances[target_id] = get_balance(target_id) - info['amount']
            await context.bot.send_message(chat_id=target_id, text=f"🎉 KUBIKUZA KWEMEJWE!\n\n💸 {info['amount']} Rwf\n📱 Kuri: {info['number']}\n💰 Balance: {get_balance(target_id)} Rwf", reply_markup=get_main_menu())
            await query.message.reply_text(f"✅ Wemeje kubikuza kwa {target_id}: {info['amount']} Rwf")
        return
    if data.startswith("reject_wd_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_withdraw:
            info = pending_withdraw.pop(target_id)
            await context.bot.send_message(chat_id=target_id, text=f"❌ Kubikuza kwawe kwa {info['amount']} Rwf ntikwemejwe.", reply_markup=get_main_menu())
            await query.message.reply_text(f"❌ Wanze kubikuza kwa {target_id}")
        return
    if data.startswith("write_link_"):
        target_id = int(data.split("_")[2])
        waiting_link_for[ADMIN_ID] = target_id
        await query.message.reply_text(f"✍️ Andika LINK ushaka kohereza:")
        return
    if data.startswith("approve_work_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_link:
            pending_link.pop(target_id)
        new_balance = add_money(target_id, 100)
        name = user_names.get(target_id, "Umuntu")
        await context.bot.send_message(chat_id=target_id, text=f"🎉 CONGRATS {name}!\n\n✅ Wakorewe neza!\n💰 Wabonye: +100 Rwf\n💰 Balance: {new_balance} Rwf", reply_markup=get_main_menu())
        # --- GIHEMBO CY'UWATUMIYE ---
        ref = user_referrers.get(target_id)
        if ref:
            rb = add_money(ref, 20)
            try:
                await context.bot.send_message(chat_id=ref, text=f"🎉 Wabonye +20 Rwf! Uwo watumiye {name} yakoze akazi.\nBalance: {rb} Rwf", reply_markup=get_main_menu())
            except: pass
        await query.message.reply_text(f"✅ Wemeje {target_id}! Yahawe 100, uwamutumiye yahawe 20.")
        return
    if data.startswith("reject_work_"):
        target_id = int(data.split("_")[2])
        if target_id in pending_link:
            pending_link.pop(target_id)
        await context.bot.send_message(chat_id=target_id, text="❌ Ntibyemejwe. Ongera ugerageze.", reply_markup=get_main_menu())
        await query.message.reply_text(f"❌ Wanze {target_id}")
        return
    if data.startswith("askreply_"):
        target_id = int(data.split("_")[1])
        waiting_reply[ADMIN_ID] = target_id
        await query.message.reply_text(f"✍️ Andika ubutumwa:")
        return

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.strip()
    user_names[user.id] = user.first_name
    if user.id == ADMIN_ID and ADMIN_ID in waiting_link_for:
        target_id = waiting_link_for.pop(ADMIN_ID)
        if target_id in pending_link:
            pending_link[target_id] = "link_sent"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ NAKOZE - CHECK ✔️", callback_data="check_done")],[InlineKeyboardButton("❌ CANCEL LINK", callback_data="cancel_link")]])
        await context.bot.send_message(chat_id=target_id, text=f"🔗 Dore link yo gukorera:\n\n{text}\n\n1. Fungura muri telephone irimo sim card nshya\n2. Kora verifying\n3. Nyuma ukande bouton hepfo 👇", reply_markup=kb)
        await update.message.reply_text(f"✅ Link yoherejwe kuri {target_id}!")
        return
    if user.id == ADMIN_ID and ADMIN_ID in waiting_reply:
        target_id = waiting_reply.pop(ADMIN_ID)
        await context.bot.send_message(chat_id=target_id, text=f"💬 Ubutumwa buvuye kuri Admin:\n\n{text}", reply_markup=get_main_menu())
        await update.message.reply_text(f"✅ Bwoherejwe kuri {target_id}")
        return
    if user.id in waiting_withdraw_amount:
        clean = text.replace("Rwf","").replace("rwf","").replace(",","").replace(" ","").strip()
        if not clean.isdigit():
            await update.message.reply_text("⚠️ Andika imibare gusa. Urugero: 5000", reply_markup=get_main_menu())
            return
        amount = int(clean)
        bal = get_balance(user.id)
        if amount <= 99:
            await update.message.reply_text("⚠️ Ingano igomba kuba irenze 99.", reply_markup=get_main_menu())
            return
        if amount > bal:
            await update.message.reply_text(f"❌ Ntabwo ufite ayo mafaranga! Balance: {bal} Rwf", reply_markup=get_main_menu())
            return
        waiting_withdraw_amount.pop(user.id)
        waiting_withdraw_number[user.id] = amount
        await update.message.reply_text(f"✅ Ushaka kubikuza {amount} Rwf.\n\nUbu andika numero yawe: 0781234567", reply_markup=get_main_menu())
        return
    if user.id in waiting_withdraw_number:
        cn = text.replace(" ","").replace("+","").replace("-","").strip()
        if not cn.isdigit() or len(cn) != 10 or not cn.startswith("07"):
            await update.message.reply_text("⚠️ Numero siyo. Andika 0781234567", reply_markup=get_main_menu())
            return
        amount = waiting_withdraw_number.pop(user.id)
        pending_withdraw[user.id] = {"amount": amount, "number": cn, "name": user.first_name}
        kb_admin = [[InlineKeyboardButton("✅ EMEZA", callback_data=f"approve_wd_{user.id}"), InlineKeyboardButton("❌ OYA", callback_data=f"reject_wd_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"💸 GUSABA KUBIKUZA!\n\n👤 {user.first_name} | {user.id}\n💸 {amount} Rwf\n📱 {cn}\n💰 Balance: {get_balance(user.id)} Rwf", reply_markup=InlineKeyboardMarkup(kb_admin))
        kb_user = [[InlineKeyboardButton("✅ CHECKING", callback_data="check_withdraw"), InlineKeyboardButton("❌ CANCEL", callback_data="cancel_withdraw")]]
        await update.message.reply_text(f"✅ Gusaba kwakiriwe!\n\n💸 {amount} Rwf\n📱 {cn}", reply_markup=InlineKeyboardMarkup(kb_user))
        return
    if text == "🚀 Tangira Gukora":
        if user.id in pending_link:
            if pending_link[user.id] == "waiting_admin":
                await update.message.reply_text("⚠️ Ufite link usabye itararangira! Tegereza Admin.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ CANCEL LINK", callback_data="cancel_link")]]))
                return
            else:
                await update.message.reply_text("⚠️ Ufite link itararangira! Banza ukore iyo, ukande NAKOZE.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ NAKOZE - CHECK ✔️", callback_data="check_done")],[InlineKeyboardButton("❌ CANCEL LINK", callback_data="cancel_link")]]))
                return
        if not ADMIN_AVAILABLE:
            await update.message.reply_text(f"🔴 ADMIN NTAHARI UBU\nAzagaruka: Saa {ADMIN_RETURN_TIME}\nWandikire kuri WhatsApp: {WHATSAPP_NUMBER}", reply_markup=get_main_menu())
            return
        pending_link[user.id] = "waiting_admin"
        kb = [[InlineKeyboardButton("✍️ ANDIKA LINK UMUHE UBU", callback_data=f"write_link_{user.id}")],[InlineKeyboardButton("💬 Musubize", callback_data=f"askreply_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"🚀 {user.first_name} (@{user.username} | {user.id}) YASABYE LINK!", reply_markup=InlineKeyboardMarkup(kb))
        await update.message.reply_text("Sawa! Admin ariho ubu. Agiye kukwandikira link vuba. ⏳", reply_markup=get_main_menu())
        return
    if text == "🕐 Admin Ariho?":
        await update.message.reply_text(get_admin_status(), reply_markup=get_main_menu())
        return
    if text == "💰 Amafaranga Yanjye":
        await update.message.reply_text(f"💰 {user.first_name}, Balance yawe: {get_balance(user.id)} Rwf", reply_markup=get_main_menu())
        return
    if text == "🤝 Tumira Inshuti":
        await update.message.reply_text(f"Tumira inshuti:\n\nhttps://t.me/{BOT_USERNAME}?start={user.id}", reply_markup=get_main_menu())
        return
    if text == "💸 Kubikuza":
        if user.id in pending_withdraw:
            await update.message.reply_text("⚠️ Ufite kubikuza usabye itararangira!", reply_markup=get_main_menu())
            return
        bal = get_balance(user.id)
        if bal <= 0:
            await update.message.reply_text("Balance yawe ni 0 Rwf. Banza ukore ubone amafaranga.", reply_markup=get_main_menu())
            return
        waiting_withdraw_amount[user.id] = True
        await update.message.reply_text(f"💸 Balance: {bal} Rwf\n\nAndika ingano ushaka kubikuza, imibare gusa: 5000", reply_markup=get_main_menu())
        return
    if text == "❓ Ubufasha":
        await update.message.reply_text(f"❓ UKENEYE UBUFASHA?\n\n📱 {WHATSAPP_NUMBER}", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💬 Andikira kuri WhatsApp", url=WHATSAPP_LINK)]]))
        return
    kb = [[InlineKeyboardButton("💬 Musubize", callback_data=f"askreply_{user.id}")],[InlineKeyboardButton("✍️ Andika Link", callback_data=f"write_link_{user.id}")]]
    await context.bot.send_message(chat_id=ADMIN_ID, text=f"💬 UBUTUMWA!\nKuva: {user.first_name} | {user.id}\nYanditse: {text}", reply_markup=InlineKeyboardMarkup(kb))
    await update.message.reply_text("Murakoze! Ubutumwa bwawe bwakiriwe. ✅", reply_markup=get_main_menu())

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("ndahari", ndahari_command))
app.add_handler(CommandHandler("ntahari", ntahari_command))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
print("Bot irimo gukora...")
app.run_polling()
