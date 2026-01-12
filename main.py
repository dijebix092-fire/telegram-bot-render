import os
import telebot
from telebot import types
from datetime import datetime
import logging
import sqlite3
import time
import sys
import signal

# ===============================
# CONFIG
# ===============================
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8143584096  # keep your admin ID

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable not set")

logging.basicConfig(level=logging.INFO)

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")
telebot.logger.setLevel(logging.ERROR)

# ===============================
# DATABASE
# ===============================
db = sqlite3.connect("bot_state.db", check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (
    user_id INTEGER PRIMARY KEY,
    file_id TEXT,
    verified INTEGER DEFAULT 0
)
""")
db.commit()

# ===============================
# HELPERS
# ===============================
def save_screenshot(uid, file_id):
    cursor.execute(
        "INSERT OR REPLACE INTO payments (user_id, file_id, verified) VALUES (?, ?, 0)",
        (uid, file_id)
    )
    db.commit()

def get_payment(uid):
    cursor.execute(
        "SELECT file_id FROM payments WHERE user_id=? AND verified=0",
        (uid,)
    )
    return cursor.fetchone()

def approve(uid):
    cursor.execute("UPDATE payments SET verified=1 WHERE user_id=?", (uid,))
    db.commit()

def reject(uid):
    cursor.execute("DELETE FROM payments WHERE user_id=?", (uid,))
    db.commit()

# ===============================
# MENU
# ===============================
def show_menu(chat_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("📘 About", "💰 Price")
    kb.row("🏦 Payment", "📤 Verify")
    bot.send_message(chat_id, "*Main Menu 👇*", reply_markup=kb)

# ===============================
# START
# ===============================
@bot.message_handler(commands=["start"])
def start(m):
    bot.send_message(
        m.chat.id,
        "👋 *Welcome!*\n\n"
        "Your gateway to **Premium Organic Chemistry Notes**\n"
        "High-yield • Exam-focused • Crystal clear\n\n"
        "Choose an option below ⬇️"
    )
    show_menu(m.chat.id)

# ===============================
# ABOUT
# ===============================
@bot.message_handler(func=lambda m: m.text == "📘 About")
def about(m):
    bot.send_message(
        m.chat.id,
        "📘 *Organic Chemistry Premium Guide*\n\n"
        "✨ Deep conceptual clarity\n"
        "✨ Built for top exam scores\n"
        "✨ No confusion — only mastery\n"
        "✨ Trusted premium content"
    )

# ===============================
# PRICE
# ===============================
@bot.message_handler(func=lambda m: m.text == "💰 Price")
def price(m):
    bot.send_message(
        m.chat.id,
        "💰 *Price: 100 ETB*\n\n"
        "⚡ For this quality, it’s **almost FREE**\n"
        "📚 One-time payment\n"
        "🚀 Lifetime premium access\n"
        "🎯 Extremely exam-oriented"
    )

# ===============================
# PAYMENT
# ===============================
@bot.message_handler(func=lambda m: m.text == "🏦 Payment")
def payment(m):
    bot.send_message(
        m.chat.id,
        "🏦 *PAYMENT DETAILS*\n\n"
        "*CBE Bank*\n"
        "👤 *DEJENIE BIHON TILAHUN*\n"
        "💳 `1000 687 38 45 59`\n\n"
        "✨ Steps:\n"
        "1️⃣ Transfer the amount\n"
        "2️⃣ Send *payment screenshot* here\n"
        "3️⃣ Tap *📤 Verify* to request approval"
    )

# ===============================
# SCREENSHOT
# ===============================
@bot.message_handler(content_types=["photo"])
def screenshot(m):
    uid = m.from_user.id
    save_screenshot(uid, m.photo[-1].file_id)

    bot.send_message(
        m.chat.id,
        "✅ *Screenshot received*\n\n"
        "⏳ Admin verification pending\n"
        "📤 Tap *Verify* to send approval request"
    )

# ===============================
# VERIFY
# ===============================
@bot.message_handler(func=lambda m: m.text == "📤 Verify")
def verify(m):
    payment_data = get_payment(m.from_user.id)

    if not payment_data:
        bot.send_message(
            m.chat.id,
            "❌ *No screenshot found*\n\n"
            "Please send your *payment screenshot* first."
        )
        return

    file_id = payment_data[0]
    user = m.from_user

    caption = (
        "🧾 *PAYMENT VERIFICATION REQUEST*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 User ID: `{user.id}`\n"
        f"📛 Username: @{user.username or 'None'}\n"
        f"🧑 Name: {user.first_name}\n"
        f"🕒 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Approve", callback_data=f"ok_{user.id}"),
        types.InlineKeyboardButton("❌ Reject", callback_data=f"no_{user.id}")
    )

    bot.send_photo(ADMIN_ID, file_id, caption=caption, reply_markup=kb)

    bot.send_message(
        m.chat.id,
        "📨 *Verification request sent*\n"
        "⏳ Please wait — approval status will arrive soon"
    )

# ===============================
# ADMIN ACTIONS
# ===============================
@bot.callback_query_handler(func=lambda c: c.data.startswith(("ok_", "no_")))
def admin_action(c):
    if c.from_user.id != ADMIN_ID:
        return

    action, uid = c.data.split("_")
    uid = int(uid)

    if action == "ok":
        approve(uid)
        bot.send_message(
            uid,
            "🎉 *Payment Approved!*\n\n"
            "Welcome to the **Premium Notes Hub**.\n"
            "⏳ Access delivery will follow shortly."
        )
        bot.answer_callback_query(c.id, "Approved")
    else:
        reject(uid)
        bot.send_message(
            uid,
            "❌ *Payment Rejected*\n\n"
            "Please resend a *clear payment screenshot*."
        )
        bot.answer_callback_query(c.id, "Rejected")

# ===============================
# SAFE SHUTDOWN
# ===============================
def shutdown(sig, frame):
    db.close()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# ===============================
# RUN FOREVER
# ===============================
logging.info("🤖 Bot running on Render (24/7 polling)")

while True:
    try:
        bot.infinity_polling(skip_pending=True, timeout=60, long_polling_timeout=60)
    except Exception as e:
        logging.exception("Bot crashed, restarting in 5s...")
        time.sleep(5)
