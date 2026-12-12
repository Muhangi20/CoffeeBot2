import os
import json
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("9093592605:AAEPuRiEglEzVvK2FAWqUiXrzGR04Gza69g")
BOT_USERNAME = "Coffeepointsminingbot"
CLAIM_AMOUNT = 500
CLAIM_COOLDOWN = 6* 60 * 60  # 8 hours

try:
    with open("users.json", "r") as f:
        users = json.load(f)
except:
    users = {}

def save():
    with open("users.json", "w") as f:
        json.dump(users, f)

def get_user(user_id, username=""):
    user_id = str(user_id)
    if user_id not in users:
        users[user_id] = {"balance": 0, "last_claim": 0, "referrals": 0, "referred_by": None, "username": username}
        save()
    return users[user_id]

def main_menu():
    keyboard = [
        [InlineKeyboardButton("⛏️ Claim", callback_data="claim")],
        [InlineKeyboardButton("💰 Balance", callback_data="bal")],
        [InlineKeyboardButton("👥 Invite", callback_data="invite")],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    args = context.args
    me = get_user(user.id, user.username or "")
    if args and args[0] != str(user.id):
        referrer_id = args[0]
        if me["referred_by"] is None and referrer_id in users:
            me["referred_by"] = referrer_id
            users[referrer_id]["referrals"] += 1
            users[referrer_id]["balance"] += 1
            save()
            await context.bot.send_message(chat_id=int(referrer_id), text="🎉 New referral! +1 COFFEE")
    save()
    await update.message.reply_text(
        f"☕ Welcome {user.first_name} to Coffee Mining!\n\n⛏️ Claim every 8 hours\n💰 Check your balance\n👥 Invite friends, earn +1 per friend",
        reply_markup=main_menu()
    )

async def claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    me = get_user(user.id, user.username or "")
    now = int(time.time())
    left = me["last_claim"] + CLAIM_COOLDOWN - now
    if left > 0:
        h = left // 3600
        m = (left % 3600) // 60
        text = f"⏳ Wait {h}h {m}m before next claim.\nBalance: {me['balance']} COFFEE"
    else:
        me["balance"] += CLAIM_AMOUNT
        me["last_claim"] = now
        save()
        text = f"✅ You claimed +{CLAIM_AMOUNT} COFFEE!\nBalance: {me['balance']} COFFEE"
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.reply_text(text, reply_markup=main_menu())
    else:
        await update.message.reply_text(text, reply_markup=main_menu())

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    me = get_user(user.id, user.username or "")
    text = f"💰 Your Balance: {me['balance']} COFFEE\n👥 Referrals: {me['referrals']}"
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.reply_text(text, reply_markup=main_menu())
    else:
        await update.message.reply_text(text, reply_markup=main_menu())

async def invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user(user.id, user.username or "")
    link = f"https://t.me/{BOT_USERNAME}?start={user.id}"
    text = f"👥 Invite friends!\n\nYour link:\n{link}\n\nYou earn +1 COFFEE per friend who joins."
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.reply_text(text, reply_markup=main_menu())
    else:
        await update.message.reply_text(text, reply_markup=main_menu())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if q.data == "claim":
        await claim(update, context)
    elif q.data == "bal":
        await balance(update, context)
    elif q.data == "invite":
        await invite(update, context)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("claim", claim))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("invite", invite))
    app.add_handler(CallbackQueryHandler(buttons))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
