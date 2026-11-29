import os, json, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot is running")
    def log_message(self,*a): pass
def run_web():
    HTTPServer(("0.0.0.0",int(os.environ.get("PORT",10000))),Handler).serve_forever()
threading.Thread(target=run_web,daemon=True).start()

TOKEN=os.environ.get("TOKEN")
BOT_USERNAME=os.environ.get("BOT_USERNAME","korarwana_bot")
ADMIN_ID=int(os.environ.get("ADMIN_ID","8987587944"))
WHATSAPP_NUMBER="0735966886"
WHATSAPP_LINK="https://wa.me/250735966886"
MESSAGE_BURI_SAHA="Ushaka gutangira gukorera amafaranga, banza wandikire iyi nimero kuri WhatsApp:\n\n0735966886\n\nGukorera amafaranga bisaba ko uba uri umu agent ubarura ama sim card, cyangwa ukaba uzi umu agent watumira."
ADMIN_AVAILABLE=True; ADMIN_RETURN_TIME="14:00"; DATA_FILE="data.json"
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f: return json.load(f)
        except: pass
    return {"balances":{},"names":{},"referrals":{},"pending_link":{},"pending_withdraw":{}}
def save_data():
    try:
        with open(DATA_FILE,"w") as f: json.dump({"balances":user_balances,"names":user_names,"referrals":user_referrers,"pending_link":pending_link,"pending_withdraw":pending_withdraw},f)
    except: pass
_s=load_data()
user_balances={int(k):v for k,v in _s.get("balances",{}).items()}
user_names={int(k):v for k,v in _s.get("names",{}).items()}
user_referrers={int(k):int(v) for k,v in _s.get("referrals",{}).items() if v is not None}
pending_link={int(k):v for k,v in _s.get("pending_link",{}).items()}
pending_withdraw={int(k):v for k,v in _s.get("pending_withdraw",{}).items()}
waiting_reply={}; waiting_link_for={}; waiting_withdraw_amount={}; waiting_withdraw_number={}; waiting_broadcast={}
def get_balance(u): return user_balances.get(u,0)
def add_money(u,a):
    user_balances[u]=get_balance(u)+a; save_data(); return user_balances[u]
async def ohereza_buri_saha(context):
    for uid in list(user_names.keys()):
        try: await context.bot.send_message(chat_id=uid,text=MESSAGE_BURI_SAHA)
        except: pass
def get_admin_status():
    return "🟢 ADMIN ARIHO UBU\nYohereza link vuba. Kanda Tangira Gukora ubu." if ADMIN_AVAILABLE else f"🔴 ADMIN NTAHARI UBU\nAzagaruka: Saa {ADMIN_RETURN_TIME}\nSubiza nyuma y'icyo gihe, cyangwa wandikire kuri WhatsApp: {WHATSAPP_NUMBER}"
WELCOME_TEXT="👋 Murakaza neza!\n\nIyi bot igenewe umuntu wese ushaka gukorera amafaranga akaba afite telephone nshyashya itarafungurwaho email nyinshi cyangwa akaba afite sim card nshyashya.\n\nShyira sim card nshyashya muri telephone, fungura link uhabwa, verifying, nyuma garuka wemeze ko wakoze ibisabwa, tegereza uhabwe amafaranga yawe.\n\nNiba uri umu agent muri iyi bot wayikoreraho amafaranga 100 kuri buri sim card ubaruye.\n\nKandi watumira umuntu ukinjiza 20 kuri buri sim imwe akoreye.\n\nWemerewe kubikuza kuri Airtel cyangwa MTN."
def get_main_menu():
    return ReplyKeyboardMarkup([[KeyboardButton("🚀 Tangira Gukora")],[KeyboardButton("💰 Amafaranga Yanjye"),KeyboardButton("🤝 Tumira Inshuti")],[KeyboardButton("💸 Kubikuza"),KeyboardButton("❓ Ubufasha")],[KeyboardButton("🕐 Admin Ariho?")]],resize_keyboard=True)
async def start(update,context):
    user=update.effective_user; user_names[user.id]=user.first_name; save_data()
    if context.args:
        try:
            r=int(context.args[0])
            if r!=user.id and user.id not in user_referrers:
                user_referrers[user.id]=r; save_data()
                try: await context.bot.send_message(chat_id=r,text=f"🎉 {user.first_name} yinjiye akoresheje link yawe!\nUzabona +20 Rwf igihe azaba akoze akazi ke.")
                except: pass
        except: pass
    try: await context.bot.send_message(chat_id=ADMIN_ID,text=f"🔔 UMUNTU MUSHYA!\n\n👤 {user.first_name}\n🆔 ID: {user.id}\n📱 @{user.username}")
    except: pass
    await update.message.reply_text(f"Muraho {user.first_name} 👋\n\n"+WELCOME_TEXT+f"\n\n{get_admin_status()}\n\n👇 MENU IRI HASI AHO:",reply_markup=get_main_menu())
async def ndahari_command(update,context):
    global ADMIN_AVAILABLE
    if update.effective_user.id!=ADMIN_ID: return
    ADMIN_AVAILABLE=True; await update.message.reply_text("✅ Sawa! Ubu bot igaragaza ko URIHO.")
async def ntahari_command(update,context):
    global ADMIN_AVAILABLE,ADMIN_RETURN_TIME
    if update.effective_user.id!=ADMIN_ID: return
    if context.args: ADMIN_RETURN_TIME=context.args[0]
    ADMIN_AVAILABLE=False; await update.message.reply_text(f"✅ Sawa! Ubu bot igaragaza ko NTAHARI. Uzagaruka saa {ADMIN_RETURN_TIME}.")
async def broadcast_command(update,context):
    if update.effective_user.id!=ADMIN_ID: return
    if context.args:
        msg=" ".join(context.args); sent=0
        for uid in list(user_names.keys()):
            try: await context.bot.send_message(chat_id=uid,text=msg); sent+=1
            except: pass
        await update.message.reply_text(f"✅ Byageze kuri: {sent}"); return
    waiting_broadcast[ADMIN_ID]=True; await update.message.reply_text("✍️ Andika ubutumwa ushaka kohereza kuri BOSE ubu:")
async def broadcast_cancel(update,context):
    if update.effective_user.id!=ADMIN_ID: return
    waiting_broadcast.pop(ADMIN_ID,None); await update.message.reply_text("❌ Broadcast yacancelizwe.")
async def button(update,context):
    query=update.callback_query; await query.answer(); user=query.from_user; data=query.data
    if data=="cancel_link":
        if user.id in pending_link: pending_link.pop(user.id); save_data(); await context.bot.send_message(chat_id=ADMIN_ID,text=f"❌ {user.first_name} ({user.id}) YACANCELIZE GUSABA LINK."); await query.message.reply_text("✅ Gusaba link kwawe kwacancelizwe.",reply_markup=get_main_menu())
        return
    if data=="check_withdraw":
        if user.id not in pending_withdraw: await query.message.reply_text("Nta kubikuza usabye ubu.",reply_markup=get_main_menu()); return
        info=pending_withdraw[user.id]; kb=[[InlineKeyboardButton("✅ EMEZA - WOHEREJE",callback_data=f"approve_wd_{user.id}"),InlineKeyboardButton("❌ OYA",callback_data=f"reject_wd_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID,text=f"🔍 {user.first_name} YAKANZE CHECKING!\n\n💸 {info['amount']} Rwf\n📱 {info['number']}\n💰 Balance: {get_balance(user.id)} Rwf",reply_markup=InlineKeyboardMarkup(kb)); await query.message.reply_text("Sawa! Wohereje Checking. Tegereza Admin. ⏳",reply_markup=get_main_menu()); return
    if data=="cancel_withdraw":
        if user.id in pending_withdraw: info=pending_withdraw.pop(user.id); save_data(); await context.bot.send_message(chat_id=ADMIN_ID,text=f"❌ {user.first_name} YACANCELIZE KUBIKUZA {info['amount']} Rwf."); await query.message.reply_text("✅ Kubikuza kwacancelizwe.",reply_markup=get_main_menu())
        return
    if data=="check_done":
        kb=[[InlineKeyboardButton("✅ EMEZA +100 Rwf",callback_data=f"approve_work_{user.id}")],[InlineKeyboardButton("❌ OYA",callback_data=f"reject_work_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID,text=f"🔍 {user.first_name} (@{user.username} | {user.id}) AVUZE KO YAKOZE!\nBalance: {get_balance(user.id)} Rwf",reply_markup=InlineKeyboardMarkup(kb)); await query.message.reply_text("Sawa! Wohereje ko wakoze. Tegereza Admin. ⏳",reply_markup=get_main_menu()); return
    if user.id!=ADMIN_ID: return
    if data.startswith("approve_wd_"):
        tid=int(data.split("_")[2])
        if tid in pending_withdraw: info=pending_withdraw.pop(tid); save_data(); user_balances[tid]=get_balance(tid)-info['amount']; save_data(); await context.bot.send_message(chat_id=tid,text=f"🎉 KUBIKUZA KWEMEJWE!\n\n💸 {info['amount']} Rwf\n📱 Kuri: {info['number']}\n💰 Balance: {get_balance(tid)} Rwf",reply_markup=get_main_menu()); await query.message.reply_text(f"✅ Wemeje kubikuza kwa {tid}: {info['amount']} Rwf")
        return
    if data.startswith("reject_wd_"):
        tid=int(data.split("_")[2])
        if tid in pending_withdraw: info=pending_withdraw.pop(tid); save_data(); await context.bot.send_message(chat_id=tid,text=f"❌ Kubikuza kwawe kwa {info['amount']} Rwf ntikwemejwe.",reply_markup=get_main_menu()); await query.message.reply_text(f"❌ Wanze kubikuza kwa {tid}")
        return
    if data.startswith("write_link_"):
        waiting_link_for[ADMIN_ID]=int(data.split("_")[2]); await query.message.reply_text(f"✍️ Andika LINK ushaka kohereza:"); return
    if data.startswith("approve_work_"):
        tid=int(data.split("_")[2])
        if tid in pending_link: pending_link.pop(tid); save_data()
        nb=add_money(tid,100); name=user_names.get(tid,"Umuntu"); await context.bot.send_message(chat_id=tid,text=f"🎉 CONGRATS {name}!\n\n✅ Wakorewe neza!\n💰 Wabonye: +100 Rwf\n💰 Balance: {nb} Rwf",reply_markup=get_main_menu())
        ref=user_referrers.get(tid)
        if ref:
            rb=add_money(ref,20)
            try: await context.bot.send_message(chat_id=ref,text=f"🎉 Wabonye +20 Rwf! Uwo watumiye {name} yakoze akazi.\nBalance: {rb} Rwf",reply_markup=get_main_menu())
            except: pass
        await query.message.reply_text(f"✅ Wemeje {tid}! Yahawe 100, uwamutumiye yahawe 20."); return
    if data.startswith("reject_work_"):
        tid=int(data.split("_")[2])
        if tid in pending_link: pending_link.pop(tid); save_data()
        await context.bot.send_message(chat_id=tid,text="❌ Ntibyemejwe. Ongera ugerageze.",reply_markup=get_main_menu()); await query.message.reply_text(f"❌ Wanze {tid}"); return
    if data.startswith("askreply_"):
        waiting_reply[ADMIN_ID]=int(data.split("_")[1]); await query.message.reply_text(f"✍️ Andika ubutumwa:"); return
async def handle_message(update,context):
    user=update.effective_user; text=update.message.text.strip(); user_names[user.id]=user.first_name; save_data()
    if user.id==ADMIN_ID and ADMIN_ID in waiting_broadcast:
        waiting_broadcast.pop(ADMIN_ID); c=0
        for uid in list(user_names.keys()):
            try: await context.bot.send_message(chat_id=uid,text=f"📢 UBUTUMWA BUVUYE KURI ADMIN:\n\n{text}",reply_markup=get_main_menu()); c+=1
            except: pass
        await update.message.reply_text(f"✅ Bwoherejwe kuri abantu {c}!"); return
    if user.id==ADMIN_ID and ADMIN_ID in waiting_link_for:
        tid=waiting_link_for.pop(ADMIN_ID)
        if tid in pending_link: pending_link[tid]="link_sent"; save_data()
        kb=InlineKeyboardMarkup([[InlineKeyboardButton("✅ NAKOZE - CHECK ✔️",callback_data="check_done")],[InlineKeyboardButton("❌ CANCEL LINK",callback_data="cancel_link")]])
        await context.bot.send_message(chat_id=tid,text=f"🔗 Dore link yo gukorera:\n\n{text}\n\n1. Fungura muri telephone irimo sim card nshya\n2. Kora verifying\n3. Nyuma ukande bouton hepfo 👇",reply_markup=kb); await update.message.reply_text(f"✅ Link yoherejwe kuri {tid}!"); return
    if user.id==ADMIN_ID and ADMIN_ID in waiting_reply:
        tid=waiting_reply.pop(ADMIN_ID); await context.bot.send_message(chat_id=tid,text=f"💬 Ubutumwa buvuye kuri Admin:\n\n{text}",reply_markup=get_main_menu()); await update.message.reply_text(f"✅ Bwoherejwe kuri {tid}"); return
    if user.id in waiting_withdraw_amount:
        clean=text.replace("Rwf","").replace("rwf","").replace(",","").replace(" ","").strip()
        if not clean.isdigit(): await update.message.reply_text("⚠️ Andika imibare gusa. Urugero: 5000",reply_markup=get_main_menu()); return
        amount=int(clean); bal=get_balance(user.id)
        if amount<=0: await update.message.reply_text("⚠️ Ingano igomba kuba irenze 0.",reply_markup=get_main_menu()); return
        if amount>bal: await update.message.reply_text(f"❌ Ntabwo ufite ayo mafaranga! Balance: {bal} Rwf",reply_markup=get_main_menu()); return
        waiting_withdraw_amount.pop(user.id); waiting_withdraw_number[user.id]=amount; await update.message.reply_text(f"✅ Ushaka kubikuza {amount} Rwf.\n\nUbu andika numero yawe: 0781234567",reply_markup=get_main_menu()); return
    if user.id in waiting_withdraw_number:
        cn=text.replace(" ","").replace("+","").replace("-","").strip()
        if not cn.isdigit() or len(cn)!=10 or not cn.startswith("07"): await update.message.reply_text("⚠️ Numero siyo. Andika 0781234567",reply_markup=get_main_menu()); return
        amount=waiting_withdraw_number.pop(user.id); pending_withdraw[user.id]={"amount":amount,"number":cn,"name":user.first_name}; save_data()
        kb_admin=[[InlineKeyboardButton("✅ EMEZA",callback_data=f"approve_wd_{user.id}"),InlineKeyboardButton("❌ OYA",callback_data=f"reject_wd_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID,text=f"💸 GUSABA KUBIKUZA!\n\n👤 {user.first_name} | {user.id}\n💸 {amount} Rwf\n📱 {cn}\n💰 Balance: {get_balance(user.id)} Rwf",reply_markup=InlineKeyboardMarkup(kb_admin))
        kb_user=[[InlineKeyboardButton("✅ CHECKING",callback_data="check_withdraw"),InlineKeyboardButton("❌ CANCEL",callback_data="cancel_withdraw")]]
        await update.message.reply_text(f"✅ Gusaba kwakiriwe!\n\n💸 {amount} Rwf\n📱 {cn}",reply_markup=InlineKeyboardMarkup(kb_user)); return
    if text=="🚀 Tangira Gukora":
        if user.id in pending_link:
            if pending_link[user.id]=="waiting_admin": await update.message.reply_text("⚠️ Ufite link usabye itararangira! Tegereza Admin.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ CANCEL LINK",callback_data="cancel_link")]])); return
            else: await update.message.reply_text("⚠️ Ufite link itararangira! Banza ukore iyo, ukande NAKOZE.",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ NAKOZE - CHECK ✔️",callback_data="check_done")],[InlineKeyboardButton("❌ CANCEL LINK",callback_data="cancel_link")]])); return
        if not ADMIN_AVAILABLE: await update.message.reply_text(f"🔴 ADMIN NTAHARI UBU\nAzagaruka: Saa {ADMIN_RETURN_TIME}\nWandikire kuri WhatsApp: {WHATSAPP_NUMBER}",reply_markup=get_main_menu()); return
        pending_link[user.id]="waiting_admin"; save_data(); kb=[[InlineKeyboardButton("✍️ ANDIKA LINK UMUHE UBU",callback_data=f"write_link_{user.id}")],[InlineKeyboardButton("💬 Musubize",callback_data=f"askreply_{user.id}")]]
        await context.bot.send_message(chat_id=ADMIN_ID,text=f"🚀 {user.first_name} (@{user.username} | {user.id}) YASABYE LINK!",reply_markup=InlineKeyboardMarkup(kb)); await update.message.reply_text("Sawa! Admin ariho ubu. Agiye kukwandikira link vuba. ⏳",reply_markup=get_main_menu()); return
    if text=="🕐 Admin Ariho?": await update.message.reply_text(get_admin_status(),reply_markup=get_main_menu()); return
    if text=="💰 Amafaranga Yanjye": await update.message.reply_text(f"💰 {user.first_name}, Balance yawe: {get_balance(user.id)} Rwf",reply_markup=get_main_menu()); return
    if text=="🤝 Tumira Inshuti": await update.message.reply_text(f"Tumira inshuti:\n\nhttps://t.me/{BOT_USERNAME}?start={user.id}",reply_markup=get_main_menu()); return
    if text=="💸 Kubikuza":
        if user.id in pending_withdraw: await update.message.reply_text("⚠️ Ufite kubikuza usabye itararangira!",reply_markup=get_main_menu()); return
        bal=get_balance(user.id)
        if bal<=0: await update.message.reply_text("Balance yawe ni 0 Rwf. Banza ukore ubone amafaranga.",reply_markup=get_main_menu()); return
        waiting_withdraw_amount[user.id]=True; await update.message.reply_text(f"💸 Balance: {bal} Rwf\n\nAndika ingano ushaka kubikuza, imibare gusa: 5000",reply_markup=get_main_menu()); return
    if text=="❓ Ubufasha": await update.message.reply_text(f"❓ UKENEYE UBUFASHA?\n\n📱 {WHATSAPP_NUMBER}",reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💬 Andikira kuri WhatsApp",url=WHATSAPP_LINK)]])); return
    kb=[[InlineKeyboardButton("💬 Musubize",callback_data=f"askreply_{user.id}")],[InlineKeyboardButton("✍️ Andika Link",callback_data=f"write_link_{user.id}")]]
    await context.bot.send_message(chat_id=ADMIN_ID,text=f"💬 UBUTUMWA!\nKuva: {user.first_name} | {user.id}\nYanditse: {text}",reply_markup=InlineKeyboardMarkup(kb)); await update.message.reply_text("Murakoze! Ubutumwa bwawe bwakiriwe. ✅",reply_markup=get_main_menu())

app=ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start",start)); app.add_handler(CommandHandler("ndahari",ndahari_command)); app.add_handler(CommandHandler("ntahari",ntahari_command)); app.add_handler(CommandHandler("broadcast",broadcast_command)); app.add_handler(CommandHandler("cancel_broadcast",broadcast_cancel)); app.add_handler(CallbackQueryHandler(button)); app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,handle_message))
if app.job_queue: app.job_queue.run_repeating(ohereza_buri_saha,interval=3600,first=3600)
print("Bot irimo gukora..."); app.run_polling()
