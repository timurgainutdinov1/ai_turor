from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.ext import Application, MessageHandler, filters

from .agent import GENERATION_STARTED, TelegramDeepAgent
from .config import Settings
from .service import IMAGE_TOO_LARGE, UNSUPPORTED_IMAGE, IncomingImage
from .storage import Store


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)


def main() -> None:
    configure_logging()
    settings = Settings.from_env()
    store = Store(settings.database_path)
    app = Application.builder().token(settings.telegram_bot_token).build()
    agent = TelegramDeepAgent(store, settings)

    async def on_message(update: Update, _context) -> None:
        user = update.effective_user
        if settings.allowed_user_ids and (user is None or user.id not in settings.allowed_user_ids):
            return

        message = update.effective_message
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
                try:
                    with reply.document.open("rb") as document:
                        await message.reply_document(
                            document=document,
                            filename=reply.document.name,
                            caption=reply.text[:1024],
                        )
                    agent.mark_delivered(reply.job_id)
                except Exception:
                    agent.mark_delivery_failed(reply.job_id)
                    raise
            else:
                await message.reply_text(reply.text)
            agent.clean_up()
        except Exception:
            logging.exception("Не удалось обработать запрос")
            await message.reply_text("Не удалось обработать запрос. Попробуйте ещё раз позже.")

    app.add_handler(MessageHandler(filters.ALL, on_message))
    try:
        app.run_polling()
    finally:
        store.close()


if __name__ == "__main__":
    main()
