from ai_tutor.config import Settings


def test_settings_loads_values_from_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text(
        "TELEGRAM_BOT_TOKEN=from-file\nLLM_API_KEY=key\nLLM_MODEL=model\n"
        "CODEX_MODEL=codex-model\nCODEX_THINKING_LEVEL=high\n"
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)

    settings = Settings.from_env()

    assert settings.telegram_bot_token == "from-file"
    assert settings.llm_api_key == "key"
    assert settings.llm_model == "model"
    assert settings.codex_model == "codex-model"
    assert settings.codex_thinking_level == "high"


def test_dotenv_does_not_override_existing_environment(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("TELEGRAM_BOT_TOKEN=from-file\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "from-environment")

    settings = Settings.from_env()

    assert settings.telegram_bot_token == "from-environment"


def test_settings_loads_allowed_user_ids(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("ALLOWED_USER_IDS", "[123, 456]")

    settings = Settings.from_env()

    assert settings.allowed_user_ids == frozenset({123, 456})
