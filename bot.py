
import asyncio
import logging
import os
import aiosqlite

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton
)

TOKEN = os.getenv("BOT_TOKEN")
DB_NAME = "onlinecity.db"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN) if TOKEN else None
dp = Dispatcher()


# СОСТОЯНИЯ
class CityState(StatesGroup):
    waiting_city = State()


# ГЛАВНОЕ МЕНЮ
def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🚌 Прибытие транспорта")
            ],
            [
                KeyboardButton(text="🏪 Часы работы заведений")
            ],
            [
                KeyboardButton(text="🚨 Опасность в регионе")
            ],
            [
                KeyboardButton(text="🌆 Сменить город")
            ]
        ],
        resize_keyboard=True
    )


# СОЗДАНИЕ БАЗЫ ДАННЫХ
async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                city TEXT
            )
        """)
        await db.commit()


# ПОЛУЧЕНИЕ ГОРОДА
async def get_city(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT city FROM users WHERE user_id = ?",
            (user_id,)
        )
        result = await cursor.fetchone()
        return result[0] if result else None


# СОХРАНЕНИЕ ГОРОДА
async def save_city(user_id, username, city):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO users (user_id, username, city)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET
                username = excluded.username,
                city = excluded.city
        """, (user_id, username, city))
        await db.commit()


# ПРИВЕТСТВИЕ
@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):

    username = message.from_user.username

    if username:
        name = "@" + username
    else:
        name = message.from_user.full_name

    city = await get_city(message.from_user.id)

    if city:
        await message.answer(
            f"С возвращением, {name}! 👋\n\n"
            f"Твой город: {city}\n"
            "Выбери нужную услугу:",
            reply_markup=main_menu()
        )
    else:
        await message.answer(
            f"Привет, {name}! 👋\n\n"
            "Добро пожаловать в OnlineCity!\n\n"
            "Я помогу тебе узнавать прибытие "
            "транспорта, часы работы заведений "
            "и получать региональные предупреждения.\n\n"
            "Напиши название своего города России:"
        )
        await state.set_state(CityState.waiting_city)


# ВЫБОР ГОРОДА
@dp.message(CityState.waiting_city)
async def choose_city(message: Message, state: FSMContext):

    city = (message.text or "").strip()

    if len(city) < 2 or len(city) > 80:
        await message.answer("Введи корректное название города.")
        return

    await save_city(
        message.from_user.id,
        message.from_user.username,
        city
    )

    await state.clear()

    await message.answer(
        f"✅ Город {city} сохранён!\n\n"
        "Теперь все запросы будут учитывать "
        "твой выбранный город.",
        reply_markup=main_menu()
    )


# СМЕНА ГОРОДА
@dp.message(F.text == "🌆 Сменить город")
async def change_city(message: Message, state: FSMContext):

    await message.answer(
        "Напиши название нового города:"
    )

    await state.set_state(CityState.waiting_city)


# ТРАНСПОРТ
@dp.message(F.text == "🚌 Прибытие транспорта")
async def transport(message: Message):

    city = await get_city(message.from_user.id)

    if not city:
        await message.answer("Сначала выбери город через /start.")
        return

    await message.answer(
        f"🚌 Город: {city}\n\n"
        "Модуль транспорта готовится к подключению.\n"
        "Для реального времени прибытия необходимо "
        "подключить источник данных выбранного города."
    )


# ЗАВЕДЕНИЯ
@dp.message(F.text == "🏪 Часы работы заведений")
async def places(message: Message):

    city = await get_city(message.from_user.id)

    if not city:
        await message.answer("Сначала выбери город.")
        return

    await message.answer(
        f"🏪 Город: {city}\n\n"
        "Напиши название заведения, которое хочешь найти."
    )


# ОПАСНОСТЬ
@dp.message(F.text == "🚨 Опасность в регионе")
async def danger(message: Message):

    city = await get_city(message.from_user.id)

    if not city:
        await message.answer("Сначала выбери город.")
        return

    await message.answer(
        f"🚨 Регион уведомлений: {city}\n\n"
        "Подключение официальных источников "
        "экстренных предупреждений ещё не завершено.\n\n"
        "Пока ориентируйся на официальные сообщения "
        "МЧС и региональных властей."
    )


# ЗАПУСК
async def main():

    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN!")

    await init_db()

    print("OnlineCity запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
