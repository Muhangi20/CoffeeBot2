import os
import json
import time
import asyncio
from flask import Flask
from threading import Thread
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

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
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {"users": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def get_user(data, user_id, username=""):
    uid = str(user_id)
    if uid not in data["users"]:
        data["users"][uid] = {
            "points": 0,
            "invites": 0,
            "referred_by": None,
            "last_claim": 0,
            "username": username
        }
    return data["users"][uid]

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
                if current not in data["users"]:
                    break
                data["users"][current]["points"] += reward
                if i == 0:
                    data["users"][current]["invites"] += 1
                current = data["users"][current].get("referred_by")
                if not current:
                    break
            save_data(data)
            try:
                await context.bot.send_message(ref_id, "🎉 New referral! +100 points")
            except:
                pass
    await update.message.reply_text(
        f"👋 Welcome {user.first_name}!\n\n"
        f"💰 Balance: {me['points']} points\n"
        f"👥 Invites: {me['invites']}\n\n"
        f"Commands:\n"
        f"/claim - Claim 500 points (every 6h)\n"
        f"/balance - Check balance\n"
        f"/refer - Get invite link\n"
        f"/tasks - Earn more"
    )

async def claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    user = update.effective_user
    me = get_user(data, user.id, user.username or "")
    now = int(time.time())
    last = me.get("last_claim", 0)
    wait = 6 * 60 * 60
    if now - last < wait:
        left = wait - (now - last)
        h = left // 3600
        m = (left % 3600) // 60
        await update.message.reply_text(f"⏳ Claim in {h}h {m}m")
        return
    me["last_claim"] = now
    me["points"] += 500
    save_data(data)
    await update.message.reply_text(f"✅ Claimed +500 points!\n💰 Balance: {me['points']}")

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    me = get_user(data, update.effective_user.id)
    await update.message.reply_text(f"💰 Balance: {me['points']} points\n👥 Invites: {me['invites']}")

async def refer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    bot_name = (await context.bot.get_me()).username
    await update.message.reply_text(f"🔗 Your link:\nhttps://t.me/{bot_name}?start={uid}\n\nLevel 1: +100\nLevel 2: +50\nLevel 3: +25\nLevel 4: +5")

async def tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 Tasks coming soon!\nUse /refer to earn.")

def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    Thread(target=run_flask, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("claim", claim))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("refer", refer))
    app.add_handler(CommandHandler("tasks", tasks))
    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
