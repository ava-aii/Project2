import asyncio
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

load_dotenv()


def load_token() -> str:
    token = os.getenv("BOT_TOKEN")
    if token:
        return token.strip()
    raise RuntimeError("Не найден Токен бота, добавьте в .env")


dp = Dispatcher()
feedback_router = Router()


@dp.message(CommandStart())
async def start_handler(message: Message) -> None:
    name = message.from_user.first_name if message.from_user else "друг"
    await message.answer(
        f"Привет, {name}! Я учебный бот на aiogram.\n"
        "Команда /help покажет подсказку."
    )


@dp.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "Доступные команды и функции:\n"
        "/start - начать\n"
        "/help - помощь\n"
        "Напишите 'отзыв: ваш текст' — чтобы оставить отзыв\n"
        "Напишите 'спасибо' — чтобы получить ответ"
    )


@feedback_router.message(F.text.lower().startswith("отзыв:"))
async def feedback_handler(message: Message) -> None:
    review_text = message.text[6:].strip()
    await message.answer(f"Отзыв принят! Спасибо за обратную связь.\n/Ваш отзыв: {review_text}")


@feedback_router.message(F.text.lower() == "спасибо")
async def thanks_handler(message: Message) -> None:
    await message.answer("Пожалуйста! Всегда рад помочь 😊")


dp.include_router(feedback_router)


@dp.message()
async def echo_handler(message: Message) -> None:
    if message.text:
        await message.answer(f"Получил текст: {message.text}")
    else:
        await message.answer("Умею отвечать только на текстовые сообщения.")


async def main() -> None:
    bot = Bot(token=load_token())
    async with bot:
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
