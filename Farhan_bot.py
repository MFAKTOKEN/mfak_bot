import time
import sqlite3
import random
import os
from flask import Flask
from threading import Thread
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

# Flask app for keeping repl alive
app = Flask(__name__)
@app.route('/')
def home():
    return "🤖 MFAK Mining Bot is Running!"
def run():
    app.run(host='0.0.0.0', port=8080)
def keep_alive():
    server = Thread(target=run)
    server.start()

# Database Setup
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
    claimed_airdrop INTEGER DEFAULT 0,
    total_mined INTEGER DEFAULT 0
)
""")
conn.commit()

# Settings
ADMIN_WALLET = "0x42566C414f4b8E1316799f8B93F8b2F7a5F3643c"
GAS_FEE_PERCENT = 30
DAILY_BONUS = 50
AIRDROP_AMOUNT = 100
MIN_WITHDRAWAL = 100

# Commands
def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        ref_id = None
        if context.args:
            try:
                ref_id = int(context.args[0])
                cursor.execute("SELECT * FROM users WHERE user_id=?", (ref_id,))
                if cursor.fetchone():
                    cursor.execute("UPDATE users SET balance = balance + 10 WHERE user_id=?", (ref_id,))
                    conn.commit()
            except:
                ref_id = None
        
        cursor.execute("INSERT INTO users (user_id, balance, last_mine, power, last_daily, ref_by) VALUES (?, ?, ?, ?, ?, ?)",
                      (user_id, 10, 0, 1, 0, ref_id))
        conn.commit()
        
        welcome_msg = f"""
🚀 **MFAK Mining Bot में आपका स्वागत है, {username}!**

💰 **उपलब्ध कमांड्स:**
/mine - सिक्के माइन करें (हर 1 मिनट में)
/balance - अपना बैलेंस चेक करें
/daily - रोजाना 50 सिक्के का बोनस लें
/airdrop - 100 सिक्के का फ्री एयरड्रॉप लें
/upgrade - अपनी माइनिंग पावर बढ़ाएं
/withdraw - सिक्के निकालें (न्यूनतम 100)
/refer - अपना रेफरल लिंक प्राप्त करें
/stats - अपनी स्टैट्स देखें

⚡ **शुरुआती बोनस:** 10 सिक्के
        """
        update.message.reply_text(welcome_msg, parse_mode='Markdown')
    else:
        update.message.reply_text("🤖 आप पहले से ही बॉट में रजिस्टर्ड हैं!")

def mine(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    cursor.execute("SELECT balance, last_mine, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, last_mine, power = row
        now = int(time.time())
        
        if now - last_mine >= 60:
            mined_coins = power
            new_balance = balance + mined_coins
            
            cursor.execute("UPDATE users SET balance=?, last_mine=?, total_mined = total_mined + ? WHERE user_id=?", 
                          (new_balance, now, mined_coins, user_id))
            conn.commit()
            
            update.message.reply_text(f"⛏️ **{username} ने {mined_coins} सिक्के माइन किए!**\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            wait_time = 60 - (now - last_mine)
            update.message.reply_text(f"⏳ कृपया {wait_time} सेकंड प्रतीक्षा करें फिर दोबारा माइन करें।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें।")

def balance(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power, total_mined FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, power, total_mined = row
        update.message.reply_text(
            f"💰 **आपकी जानकारी:**\n"
            f"• बैलेंस: {balance} सिक्के\n"
            f"• माइनिंग पावर: {power} सिक्के/मिनट\n"
            f"• कुल माइन किए: {total_mined} सिक्के"
        )
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def daily(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    now = int(time.time())
    
    cursor.execute("SELECT balance, last_daily FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, last_daily = row
        
        if now - last_daily >= 86400:
            new_balance = balance + DAILY_BONUS
            cursor.execute("UPDATE users SET balance=?, last_daily=? WHERE user_id=?", 
                          (new_balance, now, user_id))
            conn.commit()
            
            update.message.reply_text(f"🎁 **रोजाना बोनस!**\nआपको {DAILY_BONUS} सिक्के मिले!\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            next_daily = 86400 - (now - last_daily)
            hours = next_daily // 3600
            minutes = (next_daily % 3600) // 60
            
            update.message.reply_text(f"⏳ अगला डेली बोनस {hours} घंटे {minutes} मिनट में उपलब्ध होगा।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def airdrop(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, claimed_airdrop FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, claimed_airdrop = row
        
        if claimed_airdrop == 0:
            new_balance = balance + AIRDROP_AMOUNT
            cursor.execute("UPDATE users SET balance=?, claimed_airdrop=1 WHERE user_id=?", 
                          (new_balance, user_id))
            conn.commit()
            
            update.message.reply_text(f"🎉 **एयरड्रॉप प्राप्त हुआ!**\nआपको {AIRDROP_AMOUNT} सिक्के मिले!\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            update.message.reply_text("❌ आप पहले ही एयरड्रॉप क्लेम कर चुके हैं!")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def upgrade(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, power = row
        upgrade_cost = power * 100
        
        if balance >= upgrade_cost:
            new_balance = balance - upgrade_cost
            new_power = power + 1
            
            cursor.execute("UPDATE users SET balance=?, power=? WHERE user_id=?", 
                          (new_balance, new_power, user_id))
            conn.commit()
            
            update.message.reply_text(
                f"⚡ **माइनिंग पावर अपग्रेड हुई!**\n"
                f"• नई माइनिंग पावर: {new_power} सिक्के/मिनट\n"
                f"• खर्च: {upgrade_cost} सिक्के\n"
                f"• नया बैलेंस: {new_balance} सिक्के"
            )
        else:
            update.message.reply_text(f"❌ अपग्रेड के लिए {upgrade_cost} सिक्के चाहिए। आपके पास सिर्फ {balance} सिक्के हैं।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def withdraw(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance = row[0]
        
        if balance >= MIN_WITHDRAWAL:
            gas_fee = (balance * GAS_FEE_PERCENT) // 100
            user_receive = balance - gas_fee
            
            cursor.execute("UPDATE users SET balance=0 WHERE user_id=?", (user_id,))
            conn.commit()
            
            update.message.reply_text(
                f"✅ **निकासी सफल!**\n"
                f"• प्राप्त सिक्के: {user_receive}\n"
                f"• गैस फी ({GAS_FEE_PERCENT}%): {gas_fee} सिक्के\n"
                f"• एडमिन वॉलेट: {ADMIN_WALLET}\n\n"
                f"💰 अपने सिक्के प्राप्त करने के लिए एडमिन से संपर्क करें!"
            )
        else:
            update.message.reply_text(f"❌ न्यूनतम निकासी {MIN_WITHDRAWAL} सिक्के है। आपके पास सिर्फ {balance} सिक्के हैं。")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def refer(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    bot_username = context.bot.username
    ref_link = f"https://t.me/{bot_username}?start={user_id}"
    
    update.message.reply_text(
        f"📣 **अपने दोस्तों को आमंत्रित करें और पुरस्कार कमाएं!**\n\n"
        f"🔗 आपका रेफरल लिंक:\n{ref_link}\n\n"
        f"• जब कोई आपके लिंक से जुड़ेगा, तो आपको **10 सिक्के** मिलेंगे!\n"
        f"• आपके referral से जुड़ने वाले को **5 अतिरिक्त सिक्के** मिलेंगे!"
    )

def stats(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power, total_mined FROM users WHERE user_id=?", (user_id,))
    user_row = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    
    if user_row:
        balance, power, total_mined = user_row
        
        update.message.reply_text(
            f"📊 **सिस्टम स्टैटिस्टिक्स:**\n"
            f"• कुल उपयोगकर्ता: {total_users}\n\n"
            f"💰 **आपकी स्टैट्स:**\n"
            f"• बैलेंस: {balance} सिक्के\n"
            f"• माइनिंग पावर: {power} सिक्के/मिनट\n"
            f"• कुल माइन किए: {total_mined} सिक्के"
        )
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

# Main Function
def main():
    keep_alive()  # Start flask server
    
    TOKEN = "8337732211:AAExYt93KImg7BgCs_NX0wWZs6SqyI652zY"
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    # Add command handlers
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mine", mine))
    dp.add_handler(CommandHandler("balance", balance))
    dp.add_handler(CommandHandler("daily", daily))
    dp.add_handler(CommandHandler("airdrop", airdrop))
    dp.add_handler(CommandHandler("upgrade", upgrade))
    dp.add_handler(CommandHandler("withdraw", withdraw))
    dp.add_handler(CommandHandler("refer", refer))
    dp.add_handler(CommandHandler("stats", stats))

    print("🤖 बॉट शुरू हो रहा है...")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()import time
import sqlite3
import random
import os
from flask import Flask
from threading import Thread
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

# Flask app for keeping repl alive
app = Flask(__name__)
@app.route('/')
def home():
    return "🤖 MFAK Mining Bot is Running!"
def run():
    app.run(host='0.0.0.0', port=8080)
def keep_alive():
    server = Thread(target=run)
    server.start()

# Database Setup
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
    claimed_airdrop INTEGER DEFAULT 0,
    total_mined INTEGER DEFAULT 0
)
""")
conn.commit()

# Settings
ADMIN_WALLET = "0x42566C414f4b8E1316799f8B93F8b2F7a5F3643c"
GAS_FEE_PERCENT = 30
DAILY_BONUS = 50
AIRDROP_AMOUNT = 100
MIN_WITHDRAWAL = 100

# Commands
def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if cursor.fetchone() is None:
        ref_id = None
        if context.args:
            try:
                ref_id = int(context.args[0])
                cursor.execute("SELECT * FROM users WHERE user_id=?", (ref_id,))
                if cursor.fetchone():
                    cursor.execute("UPDATE users SET balance = balance + 10 WHERE user_id=?", (ref_id,))
                    conn.commit()
            except:
                ref_id = None
        
        cursor.execute("INSERT INTO users (user_id, balance, last_mine, power, last_daily, ref_by) VALUES (?, ?, ?, ?, ?, ?)",
                      (user_id, 10, 0, 1, 0, ref_id))
        conn.commit()
        
        welcome_msg = f"""
🚀 **MFAK Mining Bot में आपका स्वागत है, {username}!**

💰 **उपलब्ध कमांड्स:**
/mine - सिक्के माइन करें (हर 1 मिनट में)
/balance - अपना बैलेंस चेक करें
/daily - रोजाना 50 सिक्के का बोनस लें
/airdrop - 100 सिक्के का फ्री एयरड्रॉप लें
/upgrade - अपनी माइनिंग पावर बढ़ाएं
/withdraw - सिक्के निकालें (न्यूनतम 100)
/refer - अपना रेफरल लिंक प्राप्त करें
/stats - अपनी स्टैट्स देखें

⚡ **शुरुआती बोनस:** 10 सिक्के
        """
        update.message.reply_text(welcome_msg, parse_mode='Markdown')
    else:
        update.message.reply_text("🤖 आप पहले से ही बॉट में रजिस्टर्ड हैं!")

def mine(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    username = update.effective_user.first_name
    
    cursor.execute("SELECT balance, last_mine, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, last_mine, power = row
        now = int(time.time())
        
        if now - last_mine >= 60:
            mined_coins = power
            new_balance = balance + mined_coins
            
            cursor.execute("UPDATE users SET balance=?, last_mine=?, total_mined = total_mined + ? WHERE user_id=?", 
                          (new_balance, now, mined_coins, user_id))
            conn.commit()
            
            update.message.reply_text(f"⛏️ **{username} ने {mined_coins} सिक्के माइन किए!**\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            wait_time = 60 - (now - last_mine)
            update.message.reply_text(f"⏳ कृपया {wait_time} सेकंड प्रतीक्षा करें फिर दोबारा माइन करें।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें।")

def balance(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power, total_mined FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, power, total_mined = row
        update.message.reply_text(
            f"💰 **आपकी जानकारी:**\n"
            f"• बैलेंस: {balance} सिक्के\n"
            f"• माइनिंग पावर: {power} सिक्के/मिनट\n"
            f"• कुल माइन किए: {total_mined} सिक्के"
        )
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def daily(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    now = int(time.time())
    
    cursor.execute("SELECT balance, last_daily FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, last_daily = row
        
        if now - last_daily >= 86400:
            new_balance = balance + DAILY_BONUS
            cursor.execute("UPDATE users SET balance=?, last_daily=? WHERE user_id=?", 
                          (new_balance, now, user_id))
            conn.commit()
            
            update.message.reply_text(f"🎁 **रोजाना बोनस!**\nआपको {DAILY_BONUS} सिक्के मिले!\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            next_daily = 86400 - (now - last_daily)
            hours = next_daily // 3600
            minutes = (next_daily % 3600) // 60
            
            update.message.reply_text(f"⏳ अगला डेली बोनस {hours} घंटे {minutes} मिनट में उपलब्ध होगा।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def airdrop(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, claimed_airdrop FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, claimed_airdrop = row
        
        if claimed_airdrop == 0:
            new_balance = balance + AIRDROP_AMOUNT
            cursor.execute("UPDATE users SET balance=?, claimed_airdrop=1 WHERE user_id=?", 
                          (new_balance, user_id))
            conn.commit()
            
            update.message.reply_text(f"🎉 **एयरड्रॉप प्राप्त हुआ!**\nआपको {AIRDROP_AMOUNT} सिक्के मिले!\n💰 नया बैलेंस: {new_balance} सिक्के")
        else:
            update.message.reply_text("❌ आप पहले ही एयरड्रॉप क्लेम कर चुके हैं!")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def upgrade(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance, power = row
        upgrade_cost = power * 100
        
        if balance >= upgrade_cost:
            new_balance = balance - upgrade_cost
            new_power = power + 1
            
            cursor.execute("UPDATE users SET balance=?, power=? WHERE user_id=?", 
                          (new_balance, new_power, user_id))
            conn.commit()
            
            update.message.reply_text(
                f"⚡ **माइनिंग पावर अपग्रेड हुई!**\n"
                f"• नई माइनिंग पावर: {new_power} सिक्के/मिनट\n"
                f"• खर्च: {upgrade_cost} सिक्के\n"
                f"• नया बैलेंस: {new_balance} सिक्के"
            )
        else:
            update.message.reply_text(f"❌ अपग्रेड के लिए {upgrade_cost} सिक्के चाहिए। आपके पास सिर्फ {balance} सिक्के हैं।")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def withdraw(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    
    if row:
        balance = row[0]
        
        if balance >= MIN_WITHDRAWAL:
            gas_fee = (balance * GAS_FEE_PERCENT) // 100
            user_receive = balance - gas_fee
            
            cursor.execute("UPDATE users SET balance=0 WHERE user_id=?", (user_id,))
            conn.commit()
            
            update.message.reply_text(
                f"✅ **निकासी सफल!**\n"
                f"• प्राप्त सिक्के: {user_receive}\n"
                f"• गैस फी ({GAS_FEE_PERCENT}%): {gas_fee} सिक्के\n"
                f"• एडमिन वॉलेट: {ADMIN_WALLET}\n\n"
                f"💰 अपने सिक्के प्राप्त करने के लिए एडमिन से संपर्क करें!"
            )
        else:
            update.message.reply_text(f"❌ न्यूनतम निकासी {MIN_WITHDRAWAL} सिक्के है। आपके पास सिर्फ {balance} सिक्के हैं。")
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

def refer(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    bot_username = context.bot.username
    ref_link = f"https://t.me/{bot_username}?start={user_id}"
    
    update.message.reply_text(
        f"📣 **अपने दोस्तों को आमंत्रित करें और पुरस्कार कमाएं!**\n\n"
        f"🔗 आपका रेफरल लिंक:\n{ref_link}\n\n"
        f"• जब कोई आपके लिंक से जुड़ेगा, तो आपको **10 सिक्के** मिलेंगे!\n"
        f"• आपके referral से जुड़ने वाले को **5 अतिरिक्त सिक्के** मिलेंगे!"
    )

def stats(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    
    cursor.execute("SELECT balance, power, total_mined FROM users WHERE user_id=?", (user_id,))
    user_row = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    
    if user_row:
        balance, power, total_mined = user_row
        
        update.message.reply_text(
            f"📊 **सिस्टम स्टैटिस्टिक्स:**\n"
            f"• कुल उपयोगकर्ता: {total_users}\n\n"
            f"💰 **आपकी स्टैट्स:**\n"
            f"• बैलेंस: {balance} सिक्के\n"
            f"• माइनिंग पावर: {power} सिक्के/मिनट\n"
            f"• कुल माइन किए: {total_mined} सिक्के"
        )
    else:
        update.message.reply_text("❌ कृपया पहले /start कमांड का उपयोग करें。")

# Main Function
def main():
    keep_alive()  # Start flask server
    
    TOKEN = "8337732211:AAExYt93KImg7BgCs_NX0wWZs6SqyI652zY"
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    # Add command handlers
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mine", mine))
    dp.add_handler(CommandHandler("balance", balance))
    dp.add_handler(CommandHandler("daily", daily))
    dp.add_handler(CommandHandler("airdrop", airdrop))
    dp.add_handler(CommandHandler("upgrade", upgrade))
    dp.add_handler(CommandHandler("withdraw", withdraw))
    dp.add_handler(CommandHandler("refer", refer))
    dp.add_handler(CommandHandler("stats", stats))

    print("🤖 बॉट शुरू हो रहा है...")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
