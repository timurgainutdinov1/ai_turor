from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.error import NetworkError, TelegramError
from telegram.ext import Application, MessageHandler, filters

from .agent import GENERATION_STARTED, TelegramDeepAgent
from .config import Settings
from .service import IMAGE_TOO_LARGE, UNSUPPORTED_IMAGE, IncomingImage
from .storage import Store


logger = logging.getLogger(__name__)
FALLBACK_ERROR = "Не удалось обработать запрос. Попробуйте ещё раз позже."
DELIVERY_ATTEMPTS = 3


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)


async def _safe_reply_text(message, text: str, *, job_id: str | None = None) -> None:
    try:
        await message.reply_text(text)
    except TelegramError as error:
        logger.error(
            "Telegram fallback delivery failed job_id=%s category=telegram_delivery_failed error_type=%s",
            job_id or "none",
            type(error).__name__,
        )


async def _send_document(message, reply, agent: TelegramDeepAgent) -> None:
    for attempt in range(1, DELIVERY_ATTEMPTS + 1):
        try:
            with reply.document.open("rb") as document:
                await message.reply_document(
                    document=document,
                    filename=reply.document.name,
                    caption=reply.text[:1024],
                )
            agent.mark_delivered(reply.job_id)
            return
        except NetworkError as error:
            if attempt == DELIVERY_ATTEMPTS:
                raise
            logger.warning(
                "Telegram delivery retry job_id=%s category=telegram_network_error attempt=%s/%s error_type=%s",
                reply.job_id,
                attempt,
                DELIVERY_ATTEMPTS,
                type(error).__name__,
            )
            await asyncio.sleep(2 ** (attempt - 1))


def create_message_handler(settings: Settings, agent: TelegramDeepAgent):
    chat_locks: dict[int, asyncio.Lock] = {}

    async def on_message(update: Update, _context) -> None:
        user = update.effective_user
        if settings.allowed_user_ids and (user is None or user.id not in settings.allowed_user_ids):
            return

        message = update.effective_message
        if message is None:
            return
        lock = chat_locks.setdefault(message.chat_id, asyncio.Lock())
        async with lock:
            await handle_message(message)

    async def handle_message(message) -> None:
        job_id = None
        try:
            attachment = None
            filename = "photo.jpg"
            if message.photo:
                attachment = message.photo[-1]
            elif message.document:
                image_extensions = {
                    "image/jpeg": ".jpg",
                    "image/png": ".png",
                    "image/webp": ".webp",
                    "image/gif": ".gif",
                }
                mime_type = message.document.mime_type or ""
                if mime_type in image_extensions:
                    attachment = message.document
                    filename = f"image{image_extensions[mime_type]}"
                elif mime_type.startswith("image/"):
                    await message.reply_text(UNSUPPORTED_IMAGE)
                    return

            images = ()
            if attachment:
                if attachment.file_size and attachment.file_size > settings.max_image_bytes:
                    reply = IMAGE_TOO_LARGE.format(max_megabytes=settings.max_image_bytes // (1024 * 1024))
                    await message.reply_text(reply)
                    return
                telegram_file = await attachment.get_file()
                content = bytes(await telegram_file.download_as_bytearray())
                if len(content) > settings.max_image_bytes:
                    reply = IMAGE_TOO_LARGE.format(max_megabytes=settings.max_image_bytes // (1024 * 1024))
                    await message.reply_text(reply)
                    return
                images = (IncomingImage(filename, content),)

            loop = asyncio.get_running_loop()

            def on_generation_started() -> None:
                notification = asyncio.run_coroutine_threadsafe(
                    message.reply_text(GENERATION_STARTED), loop
                )
                notification.result()

            reply = await asyncio.to_thread(
                agent.receive,
                message.chat_id,
                message.text or message.caption,
                images,
                on_generation_started=on_generation_started,
            )
            if reply.document and reply.job_id:
                job_id = reply.job_id
                try:
                    await _send_document(message, reply, agent)
                except Exception as error:
                    agent.mark_delivery_failed(reply.job_id)
                    logger.error(
                        "Telegram document delivery failed job_id=%s category=telegram_delivery_failed error_type=%s",
                        reply.job_id,
                        type(error).__name__,
                    )
                    await _safe_reply_text(message, FALLBACK_ERROR, job_id=reply.job_id)
                    return
            else:
                await message.reply_text(reply.text)
            agent.clean_up()
        except Exception as error:
            logger.error(
                "Telegram request failed job_id=%s category=telegram_request_failed error_type=%s",
                job_id or "none",
                type(error).__name__,
            )
            await _safe_reply_text(message, FALLBACK_ERROR, job_id=job_id)

    return on_message


async def on_telegram_error(_update, context) -> None:
    error = context.error
    category = "telegram_network_error" if isinstance(error, NetworkError) else "telegram_update_error"
    logger.error(
        "Telegram update failed category=%s error_type=%s",
        category,
        type(error).__name__,
    )


def register_handlers(app: Application, settings: Settings, agent: TelegramDeepAgent) -> None:
    app.add_handler(MessageHandler(filters.ALL, create_message_handler(settings, agent)))
    app.add_error_handler(on_telegram_error)


def main() -> None:
    configure_logging()
    settings = Settings.from_env()
    store = Store(settings.database_path)
    app = Application.builder().token(settings.telegram_bot_token).build()
    agent = TelegramDeepAgent(store, settings)

    register_handlers(app, settings, agent)
    try:
        app.run_polling()
    finally:
        store.close()


if __name__ == "__main__":
    main()
