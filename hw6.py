import asyncio
import os

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "linux_commands.db"
dp = Dispatcher(storage=MemoryStorage())

COMMANDS_DATA = [
    ("ls", "Показывает список файлов и папок в текущей директории."),
    ("cd", "Переходит в другую директорию."),
    ("pwd", "Показывает полный путь до текущей папки."),
    ("mkdir", "Создаёт новую папку."),
    ("rm", "Удаляет файлы или папки."),
    ("cp", "Копирует файлы или папки."),
    ("mv", "Перемещает или переименовывает файлы."),
    ("cat", "Выводит содержимое файла на экран."),
    ("touch", "Создаёт новый пустой файл."),
    ("clear", "Очищает экран терминала."),
]


class SearchForm(StatesGroup):
    command_name = State()


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Команды Linux"), KeyboardButton(text="О боте")],
        ],
        resize_keyboard=True,
    )


def back_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Назад")],
        ],
        resize_keyboard=True,
    )


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL
            )
            """
        )
        for name, description in COMMANDS_DATA:
            await db.execute(
                "INSERT OR IGNORE INTO commands (name, description) VALUES (?, ?)",
                (name, description),
            )
        await db.commit()


async def get_all_commands():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT name, description
            FROM commands
            ORDER BY id ASC
            """
        )
        return await cursor.fetchall()


async def get_command(name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT name, description
            FROM commands
            WHERE name = ?
            """,
            (name,),
        )
        return await cursor.fetchone()


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я бот-справочник по командам Linux.\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu(),
    )


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активного действия.", reply_markup=main_menu())
        return

    await state.clear()
    await message.answer("Действие отменено.", reply_markup=main_menu())


@dp.message(F.text == "Назад")
async def go_back(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Вы вернулись в главное меню:", reply_markup=main_menu())


@dp.message(F.text == "Команды Linux")
async def show_commands(message: Message, state: FSMContext):
    commands = await get_all_commands()
    lines = ["Полезные команды Linux:\n"]
    for name, description in commands:
        lines.append(f"• {name} — {description}")

    lines.append("\nВведите название команды для поиска (или /cancel для отмены):")

    await state.clear()
    await state.set_state(SearchForm.command_name)
    await message.answer("\n".join(lines), reply_markup=back_menu())


@dp.message(F.text == "О боте")
async def about_bot(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "О боте:\n"
        "Бот создан для изучения основных команд терминала Linux.",
        reply_markup=back_menu(),
    )


@dp.message(SearchForm.command_name, F.text)
async def process_search(message: Message, state: FSMContext):
    command_text = message.text.strip().lower()
    command = await get_command(command_text)

    if command is None:
        await message.answer(
            "Такой команды нет в базе.\n"
            "Попробуйте ввести другую (например: ls, cd, mkdir) или нажмите /cancel."
        )
        return

    name, description = command
    await message.answer(
        f"Команда: {name}\n"
        f"Описание: {description}\n\n"
        "Введите следующую команду или нажмите «Назад» / /cancel."
    )


async def main():
    await init_db()
    bot = Bot(token=os.getenv("BOT_TOKEN"))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
