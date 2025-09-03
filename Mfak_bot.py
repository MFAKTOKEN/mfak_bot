import time
import sqlite3
from telegram.ext import Updater, CommandHandler

# --- Database Setup ---
conn = sqlite3.connect("mining.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER,
    last_mine INTEGER,
    ref_by INTEGER,
    last_daily INTEGER,
    power INTEGER,
    claimed_airdrop INTEGER DEFAULT 0
)
""")
conn.commit()

# --- Wallet & Gas Fee Settings ---
ADMIN_WALLET = "0x42566C414f4b8E1316799f8B93F8b2F7a5F3643c"  # आपका एड्रेस
GAS_FEE_PERCENT = 30  # Withdrawal का 30% admin wallet में जाएगा

# --- Commands ---
def start(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO users (user_id, balance, last_mine, power) VALUES (?, ?, ?, ?)",
                       (user_id, 0, int(time.time()), 1))
        conn.commit()
    update.message.reply_text("🚀 Welcome to MFAK Mining Bot!\nUse /mine to start mining.")

def mine(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance, last_mine, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        balance, last_mine, power = row
        now = int(time.time())
        if now - last_mine >= 60:  # हर 1 मिनट बाद mine कर सकते हो
            balance += power
            cursor.execute("UPDATE users SET balance=?, last_mine=? WHERE user_id=?", (balance, now, user_id))
            conn.commit()
            update.message.reply_text(f"✅ You mined {power} coins!\n💰 Balance: {balance}")
        else:
            update.message.reply_text("⏳ Please wait before mining again.")
    else:
        update.message.reply_text("❌ Please use /start first.")

def balance(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        update.message.reply_text(f"💰 Your balance: {row[0]} coins")
    else:
        update.message.reply_text("❌ Please use /start first.")

def withdraw(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        balance = row[0]
        if balance > 0:
            gas_fee = (balance * GAS_FEE_PERCENT) // 100
            user_receive = balance - gas_fee
            cursor.execute("UPDATE users SET balance=0 WHERE user_id=?", (user_id,))
            conn.commit()
            update.message.reply_text(
                f"✅ Withdrawal successful!\n💵 You received: {user_receive} coins\n"
                f"⛽ Gas Fee ({GAS_FEE_PERCENT}%): {gas_fee} sent to Admin Wallet"
            )
        else:
            update.message.reply_text("⚠️ Your balance is too low to withdraw.")
    else:
        update.message.reply_text("❌ Please use /start first.")

# --- Main ---
def main():
    updater = Updater("YOUR_TELEGRAM_BOT_TOKEN", use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mine", mine))
    dp.add_handler(CommandHandler("balance", balance))
    dp.add_handler(CommandHandler("withdraw", withdraw))

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()import time
import sqlite3
from telegram.ext import Updater, CommandHandler

# --- Database Setup ---
conn = sqlite3.connect("mining.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER,
    last_mine INTEGER,
    ref_by INTEGER,
    last_daily INTEGER,
    power INTEGER,
    claimed_airdrop INTEGER DEFAULT 0
)
""")
conn.commit()

# --- Wallet & Gas Fee Settings ---
ADMIN_WALLET = "0x42566C414f4b8E1316799f8B93F8b2F7a5F3643c"  # आपका एड्रेस
GAS_FEE_PERCENT = 30  # Withdrawal का 30% admin wallet में जाएगा

# --- Commands ---
def start(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO users (user_id, balance, last_mine, power) VALUES (?, ?, ?, ?)",
                       (user_id, 0, int(time.time()), 1))
        conn.commit()
    update.message.reply_text("🚀 Welcome to MFAK Mining Bot!\nUse /mine to start mining.")

def mine(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance, last_mine, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        balance, last_mine, power = row
        now = int(time.time())
        if now - last_mine >= 60:  # हर 1 मिनट बाद mine कर सकते हो
            balance += power
            cursor.execute("UPDATE users SET balance=?, last_mine=? WHERE user_id=?", (balance, now, user_id))
            conn.commit()
            update.message.reply_text(f"✅ You mined {power} coins!\n💰 Balance: {balance}")
        else:
            update.message.reply_text("⏳ Please wait before mining again.")
    else:
        update.message.reply_text("❌ Please use /start first.")

def balance(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        update.message.reply_text(f"💰 Your balance: {row[0]} coins")
    else:
        update.message.reply_text("❌ Please use /start first.")

def withdraw(update, context):
    user_id = update.effective_user.id
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    if row:
        balance = row[0]
        if balance > 0:
            gas_fee = (balance * GAS_FEE_PERCENT) // 100
            user_receive = balance - gas_fee
            cursor.execute("UPDATE users SET balance=0 WHERE user_id=?", (user_id,))
            conn.commit()
            update.message.reply_text(
                f"✅ Withdrawal successful!\n💵 You received: {user_receive} coins\n"
                f"⛽ Gas Fee ({GAS_FEE_PERCENT}%): {gas_fee} sent to Admin Wallet"
            )
        else:
            update.message.reply_text("⚠️ Your balance is too low to withdraw.")
    else:
        update.message.reply_text("❌ Please use /start first.")

# --- Main ---
def main():
    updater = Updater("YOUR_TELEGRAM_BOT_TOKEN", use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mine", mine))
    dp.add_handler(CommandHandler("balance", balance))
    dp.add_handler(CommandHandler("withdraw", withdraw))

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
