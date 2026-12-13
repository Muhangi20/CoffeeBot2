import os, json, threading, asyncio
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

TOKEN = os.environ.get("BOT_TOKEN")
app_web = Flask(__name__)

@app_web.route("/")
def home():
    return "Bot is running!"

DATA_FILE = "data.json"
LOCK = threading.Lock()
CLAIM_AMOUNT = 500

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                return json.load(f)
        except:
            pass
    return {"users": {}, "wallets": {}, "claimed_tasks": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def get_user(data, user):
    uid = str(user.id)
    if uid not in data["users"]:
        data["users"][uid] = {"name": user.first_name or "Miner", "points": 0, "invites": 0, "referred_by": None}
    return data["users"][uid]

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⛏️ Start Mining $COFFEE", callback_data="start_mining")],
        [InlineKeyboardButton("🎁 Claim 500 points", callback_data="claim")],
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("👥 Invite", callback_data="invite")],
        [InlineKeyboardButton("📋 Tasks", callback_data="tasks")],
        [InlineKeyboardButton("👛 Wallet", callback_data="wallet")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with LOCK:
        data = load_data()
        me = get_user(data, update.effective_user)
        # Referral: /start <referrer_id>
        if context.args and str(update.effective_user.id) not in data["users"]:
            pass
        if context.args:
            ref_id = context.args[0]
            if ref_id != str(update.effective_user.id) and me.get("referred_by") is None and ref_id in data["users"]:
                me["referred_by"] = ref_id
                data["users"][ref_id]["points"] += 100
                data["users"][ref_id]["invites"] += 1
                save_data(data)
                try:
                    await context.bot.send_message(ref_id, "🎉 Someone joined with your link! +100 points")
                except:
                    pass
        save_data(data)
    await update.message.reply_text(
        f"☕ Welcome {me['name']}!\n\n⛏️ Start Mining $COFFEE\nEarn points, climb the leaderboard, and get ready for $COFFEE rewards.\n\nChoose an option below:",
        reply_markup=main_menu()
    )

async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with LOCK:
        data = load_data()
        me = get_user(data, update.effective_user)
        save_data(data)
    await update.message.reply_text(f"💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}", reply_markup=main_menu())

async def cmd_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    bot_name = (await context.bot.get_me()).username
    await update.message.reply_text(
        f"👥 Your invite link:\nhttps://t.me/{bot_name}?start={uid}\n\nEarn +100 points per friend who joins!",
        reply_markup=main_menu()
    )

async def cmd_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👛 Send your Solana wallet address now (starts with a letter, 32-44 characters).")

async def cmd_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 Tasks:", reply_markup=tasks_menu())

def tasks_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel (+200)", callback_data="task_channel")],
        [InlineKeyboardButton("🐦 Follow on X (+200)", callback_data="task_x")],
        [InlineKeyboardButton("💬 Join Group (+200)", callback_data="task_group")],
        [InlineKeyboardButton("⬅️ Back", callback_data="back")],
    ])

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = str(q.from_user.id)
    with LOCK:
        data = load_data()
        me = get_user(data, q.from_user)
        save_data(data)

    if q.data == "start_mining":
        await q.edit_message_text("⛏️ Mining started! Tap Claim to collect your 500 points.", reply_markup=main_menu())
    elif q.data == "claim":
        with LOCK:
            data = load_data()
            me = get_user(data, q.from_user)
            me["points"] += CLAIM_AMOUNT
            save_data(data)
        await q.edit_message_text(f"🎁 Claimed +{CLAIM_AMOUNT} points!\n💰 Balance: {me['points']}", reply_markup=main_menu())
    elif q.data == "balance":
        await q.edit_message_text(f"💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}", reply_markup=main_menu())
    elif q.data == "invite":
        bot_name = (await context.bot.get_me()).username
        await q.edit_message_text(f"👥 Your invite link:\nhttps://t.me/{bot_name}?start={uid}\n\nEarn +100 points per friend!", reply_markup=main_menu())
    elif q.data == "tasks":
        await q.edit_message_text("📋 Complete tasks for +200 each:", reply_markup=tasks_menu())
    elif q.data in ("task_channel", "task_x", "task_group"):
        with LOCK:
            data = load_data()
            claimed = data["claimed_tasks"].setdefault(uid, [])
            if q.data in claimed:
                await q.edit_message_text("⚠️ Already claimed this task.", reply_markup=tasks_menu())
                return
            claimed.append(q.data)
            me = get_user(data, q.from_user)
            me["points"] += 200
            save_data(data)
        await q.edit_message_text(f"✅ Task done! +200 points\n💰 Balance: {me['points']}", reply_markup=tasks_menu())
    elif q.data == "wallet":
        await q.edit_message_text("👛 Send your Solana wallet address as a message.", reply_markup=main_menu())
    elif q.data == "leaderboard":
        with LOCK:
            data = load_data()
            top = sorted(data["users"].items(), key=lambda x: x[1]["points"], reverse=True)[:10]
        text = "🏆 Top Miners:\n\n" + "\n".join([f"{i+1}. {u['name']} — {u['points']} pts" for i, (_, u) in enumerate(top)]) or "No miners yet."
        await q.edit_message_text(text, reply_markup=main_menu())
    elif q.data == "back":
        await q.edit_message_text("☕ Choose an option:", reply_markup=main_menu())

async def save_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    addr = update.message.text.strip()
    if len(addr) < 32 or len(addr) > 44 or " " in addr:
        await update.message.reply_text("❌ That doesn't look like a Solana address. Try again.")
        return
    with LOCK:
        data = load_data()
        data["wallets"][str(update.effective_user.id)] = addr
        save_data(data)
    await update.message.reply_text(f"✅ Wallet saved:\n`{addr}`", parse_mode="Markdown")

def run_bot():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    tg_app = Application.builder().token(TOKEN).build()
    tg_app.add_handler(CommandHandler("start", start))
    tg_app.add_handler(CommandHandler("balance", cmd_balance))
    tg_app.add_handler(CommandHandler("invite", cmd_invite))
    tg_app.add_handler(CommandHandler("wallet", cmd_wallet))
    tg_app.add_handler(CommandHandler("tasks", cmd_tasks))
    tg_app.add_handler(CallbackQueryHandler(button))
    tg_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, save_wallet))
    print("Bot started...")
    tg_app.run_polling(stop_signals=None)

def main():
    if not TOKEN:
        print("ERROR: BOT_TOKEN not set in Render Environment")
        return
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app_web.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
