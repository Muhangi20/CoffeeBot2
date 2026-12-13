import os, json, time, asyncio
from flask import Flask
from threading import Thread
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")
ADMIN_ID = 6479832845
DATA_FILE = "data.json"

app_flask = Flask(__name__)
@app_flask.route('/')
def home(): return "Bot is running!"
def run_flask():
    app_flask.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"users": {}}
    try:
        with open(DATA_FILE, "r") as f: return json.load(f)
    except: return {"users": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f: json.dump(data, f)

def get_user(data, user_id, username=""):
    uid = str(user_id)
    if uid not in data["users"]:
        data["users"][uid] = {"points": 0, "invites": 0, "referred_by": None, "last_claim": 0, "username": username}
    return data["users"][uid]

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⛏️ Start Mining $COFFEE", callback_data="mine")],
        [InlineKeyboardButton("🎁 Claim 500 points", callback_data="claim")],
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("👥 Invite", callback_data="invite")],
        [InlineKeyboardButton("📋 Tasks", callback_data="tasks")],
        [InlineKeyboardButton("👛 Wallet", callback_data="wallet")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leader")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user = update.effective_user
    me = get_user(data, user.id, user.username or "")
    save_data(data)
    if context.args:
        ref_id = context.args[0]
        if ref_id != str(user.id) and not me.get("referred_by"):
            me["referred_by"] = ref_id
            rewards = [100, 50, 25, 5]
            current = ref_id
            for i, reward in enumerate(rewards):
                if current not in data["users"]: break
                data["users"][current]["points"] += reward
                if i == 0: data["users"][current]["invites"] += 1
                current = data["users"][current].get("referred_by")
                if not current: break
            save_data(data)
            try: await context.bot.send_message(ref_id, "🎉 New referral! +100 points")
            except: pass
    await update.message.reply_text(
        f"☕ $COFFEE Mining -\nClaim 500 every 6 hours. 2,000 per day.\n\n"
        f"👋 Welcome {user.first_name}!\n💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}",
        reply_markup=main_menu()
    )

async def btn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = load_data()
    uid = q.from_user.id
    me = get_user(data, uid, q.from_user.username or "")
    save_data(data)
    if q.data == "mine":
        await q.edit_message_text("⛏️ Mining started! Tap Claim 500 points every 6h.", reply_markup=main_menu())
    elif q.data == "claim":
        now = int(time.time()); last = me.get("last_claim", 0); wait = 6*60*60
        if now - last < wait:
            left = wait - (now - last)
            await q.edit_message_text(f"⏳ Claim in {left//3600}h {(left%3600)//60}m", reply_markup=main_menu())
        else:
            me["last_claim"] = now; me["points"] += 500; save_data(data)
            await q.edit_message_text(f"✅ Claimed +500 points!\n💰 Balance: {me['points']}", reply_markup=main_menu())
    elif q.data == "balance":
        await q.edit_message_text(f"💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}", reply_markup=main_menu())
    elif q.data == "invite":
        bot_name = (await context.bot.get_me()).username
        await q.edit_message_text(f"🔗 Your link:\nhttps://t.me/{bot_name}?start={uid}\n\nLevel 1: +100\nLevel 2: +50\nLevel 3: +25\nLevel 4: +5", reply_markup=main_menu())
        elif q.data == "tasks":
        me.setdefault("tasks_done", [])
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Join Telegram Channel +200", url="https://t.me/CoffeeCoinUgChannal")],
            [InlineKeyboardButton("👥 Join Telegram Group +100", url="https://t.me/coffeecoinofficgroup")],
            [InlineKeyboardButton("𝕏 Follow on X +100", url="https://x.com/COFFEEonSOLAN")],
            [InlineKeyboardButton("✅ I Joined All - Claim Tasks", callback_data="claim_tasks")],
            [InlineKeyboardButton("🔙 Back", callback_data="balance")],
        ])
        await q.edit_message_text("📋 Tasks\n\nComplete tasks to earn points:", reply_markup=keyboard)
    elif q.data == "claim_tasks":
        me.setdefault("tasks_done", [])
        earned = 0
        for task, reward in [("tg_channel", 200), ("tg_group", 100), ("x_follow", 100)]:
            if task not in me["tasks_done"]:
                me["tasks_done"].append(task)
                me["points"] += reward
                earned += reward
        save_data(data)
        if earned > 0:
            await q.edit_message_text(f"✅ Tasks claimed +{earned} points!\n💰 Balance: {me['points']}", reply_markup=main_menu())
        else:
            await q.edit_message_text("✅ You already claimed all tasks!", reply_markup=main_menu())
    elif q.data == "wallet":
        await q.edit_message_text(f"👛 Wallet\nUser ID: {uid}\nBalance: {me['points']} points\n\nWallet coming soon!", reply_markup=main_menu())
    elif q.data == "leader":
        sorted_users = sorted(data["users"].items(), key=lambda x: x[1]["points"], reverse=True)[:10]
        text = "🏆 Leaderboard\n\n"
        for i, (uid2, u) in enumerate(sorted_users, 1):
            name = u.get("username") or uid2
            text += f"{i}. @{name} - {u['points']} pts\n"
        await q.edit_message_text(text, reply_markup=main_menu())

async def claim_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data(); me = get_user(data, update.effective_user.id)
    now = int(time.time()); last = me.get("last_claim", 0); wait = 6*60*60
    if now - last < wait:
        left = wait - (now - last)
        await update.message.reply_text(f"⏳ Claim in {left//3600}h {(left%3600)//60}m")
        return
    me["last_claim"] = now; me["points"] += 500; save_data(data)
    await update.message.reply_text(f"✅ Claimed +500 points!\n💰 Balance: {me['points']}", reply_markup=main_menu())

async def balance_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data(); me = get_user(data, update.effective_user.id)
    await update.message.reply_text(f"💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}", reply_markup=main_menu())

async def refer_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    bot_name = (await context.bot.get_me()).username
    await update.message.reply_text(f"🔗 Your link:\nhttps://t.me/{bot_name}?start={uid}", reply_markup=main_menu())

async def tasks_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 Tasks coming soon!\nUse /refer to earn.", reply_markup=main_menu())

def main():
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    Thread(target=run_flask, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("claim", claim_cmd))
    app.add_handler(CommandHandler("balance", balance_cmd))
    app.add_handler(CommandHandler("refer", refer_cmd))
    app.add_handler(CommandHandler("tasks", tasks_cmd))
    app.add_handler(CallbackQueryHandler(btn))
    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
