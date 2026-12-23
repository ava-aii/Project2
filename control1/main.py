import asyncio
import os 

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import init_db
from handlers import router

load_dotenv()

async def main():
    await init_db()

    bot = Bot(token=os.getenv("BOT_TOKEN"))
    dp = Dispatcher(storage=MemoryStorage())

    await dp.start_polling(bot)

if __name__== "__main__":
    asyncio.run(main())
    