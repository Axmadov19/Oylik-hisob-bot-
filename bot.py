
import asyncio
import os
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, BotCommand, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from dotenv import load_dotenv

# =========================
# CONFIGURATION
# =========================

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida topilmadi!")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# =========================
# DATABASE
# =========================

db = sqlite3.connect("salary.db")
db.execute("""
CREATE TABLE IF NOT EXISTS salaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    date TEXT NOT NULL
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    language TEXT DEFAULT 'uz'
)
""")
db.commit()


def get_language(user_id):
    row = db.execute(
        "SELECT language FROM users WHERE user_id = ?",
        (user_id,)
    ).fetchone()
    return row[0] if row else "uz"


def set_language(user_id, language):
    db.execute(
        """
        INSERT INTO users (user_id, language)
        VALUES (?, ?)
        ON CONFLICT(user_id)
        DO UPDATE SET language = excluded.language
        """,
        (user_id, language)
    )
    db.commit()


# =========================
# TRANSLATIONS
# =========================

TEXT = {
    "uz": {
        "welcome": (
            "👋 Assalomu alaykum!\n\n"
            "💼 Salary Bot xizmatiga xush kelibsiz!\n"
            "Bu yerda maoshingizni hisoblash va "
            "daromadingizni kuzatishingiz mumkin.\n\n"
            "Boshlash uchun /salary buyrug'ini yuboring."
        ),
        "salary": "💰 Oylik maoshingizni so'mda kiriting:",
        "saved": "✅ Maoshingiz muvaffaqiyatli saqlandi!\n\n"
                 "💰 Maosh: {amount:,.0f} so'm\n"
                 "📅 Sana: {date}",
        "invalid": "❌ Noto'g'ri summa! Faqat musbat raqam kiriting.",
        "stats_empty": "📊 Hozircha statistikangiz mavjud emas.",
        "stats": (
            "📊 MAOSH STATISTIKASI\n\n"
            "🔢 Hisoblar: {count}\n"
            "💰 Jami: {total:,.0f} so'm\n"
            "📈 O'rtacha: {average:,.0f} so'm\n"
            "🏆 Eng yuqori: {maximum:,.0f} so'm"
        ),
        "history_empty": "📂 Hisoblar tarixi hozircha bo'sh.",
        "history": "📂 HISOBLAR TARIXI\n\n{items}",
        "help": (
            "📖 BOTDAN FOYDALANISH\n\n"
            "/start - Botni ishga tushirish\n"
            "/salary - Maoshni hisoblash\n"
            "/stats - Maosh statistikasi\n"
            "/history - Hisoblar tarixi\n"
            "/help - Yordam va qo'llanma\n"
            "/lang - Tilni o'zgartirish\n\n"
            "/cancel - Joriy amalni bekor qilish"
        ),
        "lang": "🌐 Tilni tanlang:",
        "lang_changed": "✅ Til muvaffaqiyatli o'zgartirildi!",
        "cancel": "❌ Amal bekor qilindi.",
        "choose": "🇺🇿 O'zbek tili",
        "ru": "🇷🇺 Русский язык"
    },
    "ru": {
        "welcome": (
            "👋 Здравствуйте!\n\n"
            "💼 Добро пожаловать в Salary Bot!\n"
            "Здесь вы можете рассчитывать зарплату "
            "и отслеживать доходы.\n\n"
            "Для начала отправьте /salary."
        ),
        "salary": "💰 Введите сумму зарплаты в сумах:",
        "saved": "✅ Зарплата сохранена!\n\n"
                 "💰 Сумма: {amount:,.0f} сум\n"
                 "📅 Дата: {date}",
        "invalid": "❌ Неверная сумма! Введите положительное число.",
        "stats_empty": "📊 Статистика пока отсутствует.",
        "stats": (
            "📊 СТАТИСТИКА ЗАРПЛАТЫ\n\n"
            "🔢 Расчётов: {count}\n"
            "💰 Всего: {total:,.0f} сум\n"
            "📈 Среднее: {average:,.0f} сум\n"
            "🏆 Максимум: {maximum:,.0f} сум"
        ),
        "history_empty": "📂 История расчётов пока пуста.",
        "history": "📂 ИСТОРИЯ РАСЧЁТОВ\n\n{items}",
        "help": (
            "📖 ПОМОЩЬ\n\n"
            "/start - Запустить бота\n"
            "/salary - Рассчитать зарплату\n"
            "/stats - Статистика зарплаты\n"
            "/history - История расчётов\n"
            "/help - Помощь\n"
            "/lang - Изменить язык\n\n"
            "/cancel - Отменить действие"
        ),
        "lang": "🌐 Выберите язык:",
        "lang_changed": "✅ Язык успешно изменён!",
        "cancel": "❌ Действие отменено.",
        "choose": "🇺🇿 Узбекский язык",
        "ru": "🇷🇺 Русский язык"
    }
}


def tr(user_id, key):
    language = get_language(user_id)
    return TEXT[language].get(key, TEXT["uz"][key])


# =========================
# STATES
# =========================

class SalaryState(StatesGroup):
    waiting_amount = State()


# =========================
# START
# =========================

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()

    user_id = message.from_user.id

    db.execute(
        "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
        (user_id,)
    )
    db.commit()

    await message.answer(tr(user_id, "welcome"))


# =========================
# SALARY
# =========================

@dp.message(Command("salary"))
async def salary(message: Message, state: FSMContext):
    await state.set_state(SalaryState.waiting_amount)

    await message.answer(tr(message.from_user.id, "salary"))


@dp.message(SalaryState.waiting_amount)
async def save_salary(message: Message, state: FSMContext):

    user_id = message.from_user.id

    try:
        amount = float(
            message.text.replace(" ", "").replace(",", ".")
        )

        if not 0 < amount <= 1_000_000_000_000:
            raise ValueError

    except (ValueError, AttributeError):
        await message.answer(tr(user_id, "invalid"))
        return

    date = datetime.now().strftime("%d.%m.%Y %H:%M")

    db.execute(
        """
        INSERT INTO salaries (user_id, amount, date)
        VALUES (?, ?, ?)
        """,
        (user_id, amount, date)
    )
    db.commit()

    await state.clear()

    await message.answer(
        tr(user_id, "saved").format(
            amount=amount,
            date=date
        )
    )


# =========================
# STATISTICS
# =========================

@dp.message(Command("stats"))
async def stats(message: Message):

    user_id = message.from_user.id

    row = db.execute(
        """
        SELECT COUNT(*), SUM(amount), AVG(amount), MAX(amount)
        FROM salaries
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    count, total, average, maximum = row

    if not count:
        await message.answer(tr(user_id, "stats_empty"))
        return

    await message.answer(
        tr(user_id, "stats").format(
            count=count,
            total=total,
            average=average,
            maximum=maximum
        )
    )


# =========================
# HISTORY
# =========================

@dp.message(Command("history"))
async def history(message: Message):

    user_id = message.from_user.id

    rows = db.execute(
        """
        SELECT amount, date FROM salaries
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (user_id,)
    ).fetchall()

    if not rows:
        await message.answer(tr(user_id, "history_empty"))
        return

    items = ""

    for index, (amount, date) in enumerate(rows, 1):
        items += (
            f"{index}. 💰 {amount:,.0f} so'm\n"
            f"📅 {date}\n\n"
        )

    await message.answer(
        tr(user_id, "history").format(items=items)
    )


# =========================
# HELP
# =========================

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(tr(message.from_user.id, "help"))


# =========================
# LANGUAGE
# =========================

@dp.message(Command("lang"))
async def language(message: Message):

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🇺🇿 O'zbekcha",
                    callback_data="language_uz"
                ),
                InlineKeyboardButton(
                    text="🇷🇺 Русский",
                    callback_data="language_ru"
                )
            ]
        ]
    )

    await message.answer(
        tr(message.from_user.id, "lang"),
        reply_markup=keyboard
    )


@dp.callback_query(F.data.startswith("language_"))
async def change_language(callback: CallbackQuery):

    language = callback.data.split("_")[1]

    if language not in ("uz", "ru"):
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return

    set_language(callback.from_user.id, language)

    await callback.message.edit_text(
        TEXT[language]["lang_changed"]
    )

    await callback.answer()


# =========================
# CANCEL
# =========================

@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):

    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Hozir bekor qilinadigan amal yo'q.")
        return

    await state.clear()

    await message.answer(
        tr(message.from_user.id, "cancel")
    )


# =========================
# UNKNOWN COMMAND / MESSAGE
# =========================

@dp.message()
async def unknown(message: Message):

    await message.answer(
        "🤔 Bu buyruqni tushunmadim.\n\n"
        "Yordam uchun /help buyrug'ini yuboring."
    )


# =========================
# BOT COMMAND MENU
# =========================

async def main():

    commands = [
        BotCommand(
            command="start",
            description="Botni ishga tushirish"
        ),
        BotCommand(
            command="salary",
            description="Maoshni hisoblash"
        ),
        BotCommand(
            command="stats",
            description="Maosh statistikasi"
        ),
        BotCommand(
            command="history",
            description="Hisoblar tarixi"
        ),
        BotCommand(
            command="help",
            description="Yordam va qo'llanma"
        ),
        BotCommand(
            command="lang",
            description="Tilni o'zgartirish"
        )
    ]

    await bot.set_my_commands(commands)

    print("Salary Bot muvaffaqiyatli ishga tushdi!")

    try:
        await dp.start_polling(bot)
    finally:
        db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
