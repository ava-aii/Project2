import asyncio
import os

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv


load_dotenv()

DB_PATH = "purchases.db"
dp = Dispatcher(storage=MemoryStorage())


class PurchaseForm(StatesGroup):
    name = State()
    quantity = State()


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                quantity TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.commit()


async def create_purchase(user_id: int, name: str, quantity: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO purchases (user_id, name, quantity)
            VALUES (?, ?, ?)
            """,
            (user_id, name, quantity),
        )
        await db.commit()
        return cursor.lastrowid


async def get_user_purchases(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            SELECT id, name, quantity
            FROM purchases
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        )
        return await cursor.fetchall()


async def delete_purchase(user_id: int, purchase_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            DELETE FROM purchases
            WHERE id = ? AND user_id = ?
            """,
            (purchase_id, user_id),
        )
        await db.commit()
        return cursor.rowcount


def build_delete_keyboard(purchase_id: int):
    builder = InlineKeyboardBuilder()
    builder.button(text="Удалить", callback_data=f"delete:{purchase_id}")
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я помогу записывать покупки.\n\n"
        "Команды бота:\n"
        "/add — добавить покупку\n"
        "/list — список ваших покупок\n"
        "/cancel — отменить текущий ввод"
    )


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    if await state.get_state() is None:
        await message.answer("Сейчас нет активного действия.")
        return

    await state.clear()
    await message.answer("Добавление покупки отменено.")


@dp.message(Command("add"))
async def start_add_purchase(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(PurchaseForm.name)
    await message.answer("Введите название товара (для отмены отправьте /cancel):")


@dp.message(PurchaseForm.name, F.text)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if len(name) < 2:
        await message.answer("Название товара должно содержать не менее 2 символов.")
        return

    await state.update_data(name=name)
    await state.set_state(PurchaseForm.quantity)
    await message.answer("Введите количество товара:")


@dp.message(PurchaseForm.quantity, F.text)
async def process_quantity(message: Message, state: FSMContext):
    quantity = message.text.strip()

    if not quantity:
        await message.answer("Количество не может быть пустым.")
        return

    data = await state.get_data()
    purchase_id = await create_purchase(
        user_id=message.from_user.id,
        name=data["name"],
        quantity=quantity,
    )

    await state.clear()
    await message.answer(
        f"Покупка №{purchase_id} сохранена.\n"
        f"Товар: {data['name']}\n"
        f"Количество: {quantity}"
    )


@dp.message(Command("list"))
async def show_purchases(message: Message):
    rows = await get_user_purchases(message.from_user.id)

    if not rows:
        await message.answer("Ваш список покупок пуст. Добавить: /add")
        return

    await message.answer("Ваши покупки:")

    for purchase_id, name, quantity in rows:
        await message.answer(
            f"№{purchase_id}: {name} — {quantity}",
            reply_markup=build_delete_keyboard(purchase_id),
        )


@dp.callback_query(F.data.startswith("delete:"))
async def remove_purchase(callback: CallbackQuery):
    purchase_id = int(callback.data.split(":", maxsplit=1)[1])
    deleted = await delete_purchase(callback.from_user.id, purchase_id)

    if deleted == 0:
        await callback.answer("Покупка уже удалена или не найдена.", show_alert=True)
        return

    await callback.message.delete()
    await callback.answer(f"Покупка №{purchase_id} удалена.")


async def main():
    token = os.getenv("BOT_TOKEN")

    if not token:
        raise RuntimeError("BOT_TOKEN не найден. Проверьте файл .env.")

    await init_db()

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
