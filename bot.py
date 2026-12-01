import os
import sqlite3
from datetime import datetime, timedelta, timezone

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
DB = "vavilonium.db"

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS players (
                telegram_id INTEGER PRIMARY KEY,
                username TEXT,
                balance INTEGER NOT NULL DEFAULT 10000,
                last_bonus TEXT
            )
        """)

def get_player(user):
    with sqlite3.connect(DB) as con:
        con.execute("""
            INSERT OR IGNORE INTO players (telegram_id, username)
            VALUES (?, ?)
        """, (user.id, user.username or user.first_name))
        return con.execute(
            "SELECT balance, last_bonus FROM players WHERE telegram_id = ?",
            (user.id,)
        ).fetchone()

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎰 Игры", callback_data="games")],
        [InlineKeyboardButton("👑 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton("🎁 Ежедневный бонус", callback_data="bonus")],
        [InlineKeyboardButton("📜 Правила клуба", callback_data="rules")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_player(update.effective_user)
    await update.message.reply_text(
        "👑 ВАВИЛОНИУМ\n"
        "THE IMPERIAL GAMING CLUB\n\n"
        "Добро пожаловать в Императорский игровой клуб!\n\n"
        "Твой стартовый капитал — 10 000 BC.\n"
        "Фортуна благоволит достойным.",
        reply_markup=menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    player = get_player(user)
    balance, last_bonus = player

    if query.data == "profile":
        await query.edit_message_text(
            f"👑 ТВОЙ ПРОФИЛЬ\n\n"
            f"Игрок: {user.first_name}\n"
            f"Статус: Гость\n"
            f"Баланс: {balance:,} BC".replace(",", " "),
            reply_markup=menu()
        )

    elif query.data == "bonus":
        now = datetime.now(timezone.utc)
        if last_bonus:
            previous = datetime.fromisoformat(last_bonus)
            if now - previous < timedelta(hours=24):
                remaining = timedelta(hours=24) - (now - previous)
                hours = int(remaining.total_seconds() // 3600)
                minutes = int((remaining.total_seconds() % 3600) // 60)
                await query.edit_message_text(
                    f"🎁 Бонус уже получен!\n"
                    f"Следующий бонус через {hours} ч. {minutes} мин.",
                    reply_markup=menu()
                )
                return

        with sqlite3.connect(DB) as con:
            con.execute(
                "UPDATE players SET balance = balance + 500, last_bonus = ? "
                "WHERE telegram_id = ?",
                (now.isoformat(), user.id)
            )
        new_balance = get_player(user)[0]
        await query.edit_message_text(
            f"🎁 Ежедневный бонус получен!\n\n"
            f"+500 BC\nБаланс: {new_balance:,} BC".replace(",", " "),
            reply_markup=menu()
        )

    elif query.data == "games":
        await query.edit_message_text(
            "🎰 ИГРОВОЙ ЗАЛ\n\n"
            "Скоро здесь откроются:\n"
            "🎡 Рулетка\n"
            "🎰 Слоты\n"
            "🃏 Блэкджек\n"
            "♠️ Покер\n"
            "🎲 Кости\n"
            "💎 Баккара\n"
            "🎯 Колесо фортуны\n\n"
            "Игры будут использовать только виртуальные BC.",
            reply_markup=menu()
        )

    elif query.data == "rules":
        await query.edit_message_text(
            "📜 ПРАВИЛА КЛУБА\n\n"
            "1. BC — бесплатные виртуальные игровые очки.\n"
            "2. BC нельзя купить, продать или обменять на деньги.\n"
            "3. Вывод средств и денежные ставки отсутствуют.\n"
            "4. Уважайте других участников клуба.\n"
            "5. Играйте ответственно.",
            reply_markup=menu()
        )

def main():
    if not TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")

    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    print("ВАВИЛОНИУМ запущен")
    app.run_polling()

if __name__ == "__main__":
    main()
