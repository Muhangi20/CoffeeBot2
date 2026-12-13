import os
import json
import time
import threading
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from flask import Flask

TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
DATA_FILE = "data.json"

app_web = Flask(__name__)

@app_web.route("/")
def home():
    return "Bot is running!"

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
        json.dump(data, f, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()
    data["users"][str(user.id)] = {
        "name": user.first_name,
        "username": user.username,
        "joined": time.time()
    }
    save_data(data)
    keyboard = [[InlineKeyboardButton("✅ Check", callback_data="check")]]
    await update.message.reply_text(
        f"Hello {user.first_name}! 👋\nWelcome to the bot.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "check":
        await query.edit_message_text("Checked ✅")

def run_bot():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    tg_app = Application.builder().token(TOKEN).build()
    tg_app.add_handler(CommandHandler("start", start))
    tg_app.add_handler(CallbackQueryHandler(button))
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
