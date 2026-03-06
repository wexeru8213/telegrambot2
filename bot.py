import os
import asyncio
import re
import logging
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import uvicorn

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# ========== ТВОИ ДАННЫЕ ==========
TOKEN = "8714788178:AAESpaVMRWQcJJFIjIDcA4PylTAlnYHIg4I"
ADMIN_ID = 8215840669
# =================================

# Render сам создаёт эту переменную
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://localhost")
PORT = int(os.getenv("PORT", 8000))

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Список плохих слов
BAD_PATTERNS = [
    r't\.me/.*session',
    r'evilproxy',
    r'tgsession',
    r'stealer',
    r'web\.telegram\.org.*fake',
    r'tdata.*download',
    r'cracked.*tg'
]

# --- Обработчики команд ---
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("🛡️ Бот на страже.\nСмотрю за фишингом и стилерами.")

@dp.message()
async def monitor(message: types.Message):
    if not message.text:
        return
    
    text = message.text.lower()
    
    for pattern in BAD_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            await bot.forward_message(
                chat_id=ADMIN_ID,
                from_chat_id=message.chat.id,
                message_id=message.message_id
            )
            await bot.send_message(
                ADMIN_ID,
                f"⚠️ ОПАСНОСТЬ в чате {message.chat.title}\n"
                f"Автор: {message.from_user.full_name}\n"
                f"Ссылка: {message.text}"
            )
            try:
                await bot.report_spam(
                    chat_id=message.chat.id,
                    message_id=message.message_id
                )
            except:
                pass
            await message.reply("🚫 Ссылка подозрительная — репорт отправлен.")
            break

# --- Веб-сервер для Render ---
async def telegram_webhook(request: Request) -> Response:
    """Принимает обновления от Telegram"""
    update = types.Update.model_validate(await request.json(), context={"bot": bot})
    await dp.feed_update(bot, update)
    return Response()

async def health_check(request: Request) -> PlainTextResponse:
    """Render пингует этот адрес, чтобы убедиться, что бот жив"""
    return PlainTextResponse("OK")

async def main():
    # 1. Устанавливаем веб-хук (говорим Telegram: "шлёте сюда")
    webhook_url = f"{RENDER_URL}/webhook"
    await bot.set_webhook(webhook_url)
    logging.info(f"✅ Веб-хук установлен на {webhook_url}")
    
    # 2. Создаём веб-приложение
    app = Starlette(routes=[
        Route("/webhook", telegram_webhook, methods=["POST"]),
        Route("/health", health_check, methods=["GET"]),
    ])
    
    # 3. Запускаем сервер
    config = uvicorn.Config(app, host="0.0.0.0", port=PORT, log_level="info")
    server = uvicorn.Server(config)
    logging.info("✅ Бот запущен на Render!")
    await server.serve()

if __name__ == "__main__":
    asyncio.run(main())
