import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher()


def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="📚 Каталог", callback_data="catalog")
    builder.button(text="ℹ️ О боте", callback_data="about")
    builder.button(text="📅 Расписание", callback_data="schedule")
    builder.button(text="👨‍🏫 Преподаватели", callback_data="teachers")
    builder.button(text="📞 Контакты", callback_data="contacts")
    builder.adjust(1)
    return builder.as_markup()


def catalog_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🐍 Python", callback_data="course:python")
    builder.button(text="🗄 SQL", callback_data="course:sql")
    builder.button(text="🤖 Aiogram", callback_data="course:aiogram")
    builder.button(text="🌐 Django", callback_data="course:django")
    builder.button(text="⬅️ В меню", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()


def back_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ К курсам", callback_data="catalog")
    return builder.as_markup()


def back_to_home_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ В меню", callback_data="home")
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Выберите раздел:",
        reply_markup=main_menu(),
    )


@dp.callback_query(F.data == "home")
async def show_home(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Главное меню:",
        reply_markup=main_menu(),
    )


@dp.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Выберите курс:",
        reply_markup=catalog_menu(),
    )


@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Я учебный бот. Здесь можно посмотреть доступные курсы.",
        reply_markup=back_to_home_menu(),
    )


@dp.callback_query(F.data == "schedule")
async def show_schedule(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Расписание занятий:\nПн, Ср, Пт — 15:00 - 17:00\nВт, Чт, Сб — 17:00 - 19:00",
        reply_markup=back_to_home_menu(),
    )


@dp.callback_query(F.data == "teachers")
async def show_teachers(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Наши преподаватели:\n• Арнур — Python & Aiogram\n• Алина — Базы данных и SQL",
        reply_markup=back_to_home_menu(),
    )


@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery):
    await callback.answer("Напишите нам: @geeks_osh", show_alert=True)


@dp.callback_query(F.data.startswith("course:"))
async def show_course(callback: CallbackQuery):
    await callback.answer()

    course_name = callback.data.split(":", maxsplit=1)[1]

    courses = {
        "python": "🐍 Курс Python: основы языка и практика.",
        "sql": "🗄 Курс SQL: запросы, фильтрация и работа с таблицами.",
        "aiogram": "🤖 Курс Aiogram: создание Telegram-ботов на Python.",
        "django": "🌐 Курс Django: разработка сайтов и бэкенда.",
    }

    text = courses.get(course_name, "Курс не найден.")

    await callback.message.edit_text(
        text,
        reply_markup=back_menu(),
    )


@dp.callback_query()
async def unknown_callback(callback: CallbackQuery):
    await callback.answer("Действие не найдено", show_alert=True)


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте переменную окружения BOT_TOKEN")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
