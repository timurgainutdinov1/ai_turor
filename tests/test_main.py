import asyncio
import logging
from types import SimpleNamespace
import time

from telegram.error import NetworkError

from ai_tutor.agent import AgentReply
from ai_tutor.config import Settings
from ai_tutor.main import configure_logging, create_message_handler, register_handlers


def test_configure_logging_suppresses_httpx_info(caplog):
    httpx_logger = logging.getLogger("httpx")
    original_level = httpx_logger.level

    try:
        with caplog.at_level(logging.INFO):
            configure_logging()
            httpx_logger.info(
                "HTTP Request: POST https://api.telegram.org/botsecret-token/getUpdates"
            )

        assert "secret-token" not in caplog.text
    finally:
        httpx_logger.setLevel(original_level)


def settings(tmp_path):
    return Settings(
        telegram_bot_token="token",
        database_path=tmp_path / "state.sqlite",
        workspace_root=tmp_path / "jobs",
    )


class FakeMessage:
    def __init__(self, chat_id=1, *, document_error=None, text_error=None):
        self.chat_id = chat_id
        self.text = "Тема для аудитории"
        self.caption = None
        self.photo = []
        self.document = None
        self.document_error = document_error
        self.text_error = text_error
        self.replies = []

    async def reply_text(self, text):
        self.replies.append(text)
        if self.text_error:
            raise self.text_error

    async def reply_document(self, **_kwargs):
        if self.document_error:
            raise self.document_error


def update(message):
    return SimpleNamespace(
        effective_user=SimpleNamespace(id=1),
        effective_message=message,
    )


def test_document_delivery_failure_keeps_file_and_failed_status(tmp_path, monkeypatch):
    document = tmp_path / "result.html"
    document.write_text("ok")

    class Agent:
        def receive(self, *_args, **_kwargs):
            return AgentReply("Готово", document, "job-1")

        def mark_delivery_failed(self, job_id):
            self.failed = job_id

        def mark_delivered(self, _job_id):
            raise AssertionError("delivery must not be confirmed")

        def clean_up(self):
            pass

    async def no_delay(_seconds):
        pass

    monkeypatch.setattr(asyncio, "sleep", no_delay)
    agent = Agent()
    message = FakeMessage(document_error=NetworkError("Bad Gateway"))

    asyncio.run(create_message_handler(settings(tmp_path), agent)(update(message), None))

    assert agent.failed == "job-1"
    assert document.is_file()
    assert message.replies[-1] == "Не удалось обработать запрос. Попробуйте ещё раз позже."


def test_fallback_reply_failure_does_not_escape(tmp_path):
    class Agent:
        def receive(self, *_args, **_kwargs):
            raise RuntimeError("original")

    message = FakeMessage(text_error=NetworkError("Bad Gateway"))

    asyncio.run(create_message_handler(settings(tmp_path), Agent())(update(message), None))


def test_global_telegram_error_handler_is_registered(tmp_path):
    class App:
        def add_handler(self, handler):
            self.handler = handler

        def add_error_handler(self, handler):
            self.error_handler = handler

    app = App()
    register_handlers(app, settings(tmp_path), object())

    assert app.error_handler is not None


def test_messages_from_same_chat_are_processed_sequentially(tmp_path):
    class Agent:
        active = 0
        maximum = 0

        def receive(self, *_args, **_kwargs):
            self.active += 1
            self.maximum = max(self.maximum, self.active)
            time.sleep(0.05)
            self.active -= 1
            return AgentReply("Ответ")

        def clean_up(self):
            pass

    agent = Agent()
    callback = create_message_handler(settings(tmp_path), agent)

    async def run_both():
        await asyncio.gather(
            callback(update(FakeMessage(chat_id=7)), None),
            callback(update(FakeMessage(chat_id=7)), None),
        )

    asyncio.run(run_both())

    assert agent.maximum == 1
