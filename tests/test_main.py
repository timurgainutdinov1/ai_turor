import logging

from ai_tutor.main import configure_logging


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
