import asyncio
import os

import django
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.token import TokenValidationError, validate_token


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from config.settings import TELEGRAM_BOT_TOKEN  # noqa: E402
from .handlers import router  # noqa: E402


def get_bot_token() -> str:
    token = (TELEGRAM_BOT_TOKEN or "").strip().strip("\"'")
    if not token or token == "replace-me":
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not configured. Set a real BotFather token in the .env file."
        )
    try:
        validate_token(token)
    except TokenValidationError as exc:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is invalid. Check the value in .env and make sure it matches the BotFather token exactly."
        ) from exc
    return token


async def main():
    bot = Bot(token=get_bot_token())
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
