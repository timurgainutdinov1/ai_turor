import subprocess
from pathlib import Path

import pytest

from ai_tutor.codex_runner import CodexRunner, OutputTooLarge, topic_filename
from ai_tutor.config import Settings


def settings(tmp_path, max_html_bytes=100):
    return Settings(
        telegram_bot_token="token",
        database_path=tmp_path / "state.sqlite",
        workspace_root=tmp_path / "jobs",
        max_html_bytes=max_html_bytes,
    )


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        ("Обыкновенные дроби", "обыкновенные-дроби.html"),
        ("HTML/CSS: основы?", "html-css-основы.html"),
        ("!!!", "lesson.html"),
    ],
)
def test_topic_filename_is_safe_and_topic_based(topic, expected):
    assert topic_filename(topic) == expected


def test_codex_receives_model_and_thinking_level(tmp_path, monkeypatch):
    workspace = tmp_path / "job"
    workspace.mkdir()
    captured = {}

    def create_output(args, **kwargs):
        captured["args"] = args
        (Path(kwargs["cwd"]) / topic_filename("Тема")).write_text("ok")

    monkeypatch.setattr(subprocess, "run", create_output)
    configured = Settings(
        telegram_bot_token="token",
        database_path=tmp_path / "state.sqlite",
        workspace_root=tmp_path / "jobs",
        codex_model="gpt-5.4",
        codex_thinking_level="high",
    )

    CodexRunner(configured).run(workspace, "Тема", "Аудитория", "Контекст")

    assert captured["args"][captured["args"].index("--model") + 1] == "gpt-5.4"
    assert captured["args"][captured["args"].index("--config") + 1] == (
        'model_reasoning_effort="high"'
    )


def test_codex_receives_context_image_url_and_safe_sandbox(tmp_path, monkeypatch):
    workspace = tmp_path / "job"
    workspace.mkdir()
    (workspace / "context_image_1.png").write_bytes(b"image")
    captured = {}

    def create_output(args, **kwargs):
        captured["args"] = args
        captured.update(kwargs)
        (Path(kwargs["cwd"]) / topic_filename("Материал https://example.com/lesson")).write_text("ok")

    monkeypatch.setattr(subprocess, "run", create_output)
    output = CodexRunner(settings(tmp_path)).run(
        workspace,
        "Материал https://example.com/lesson",
        "7 класс",
        "Исходный диалог",
    )

    assert output == workspace / topic_filename("Материал https://example.com/lesson")
    assert captured["args"][:6] == [
        "codex",
        "--search",
        "exec",
        "--sandbox",
        "workspace-write",
        "--skip-git-repo-check",
    ]
    assert captured["args"][captured["args"].index("--image") + 1] == "context_image_1.png"
    assert "https://example.com/lesson" in captured["args"][-1]
    assert f"at {topic_filename('Материал https://example.com/lesson')} in the current directory" in captured["args"][-1]
    assert "capture_output" not in captured
    assert "text" not in captured


def test_missing_result_raises(tmp_path, monkeypatch):
    workspace = tmp_path / "job"
    workspace.mkdir()
    monkeypatch.setattr(subprocess, "run", lambda *_args, **_kwargs: None)

    with pytest.raises(RuntimeError, match="тема"):
        CodexRunner(settings(tmp_path)).run(workspace, "Тема", "Аудитория", "Контекст")


def test_too_large_result_raises(tmp_path, monkeypatch):
    workspace = tmp_path / "job"
    workspace.mkdir()

    def create_output(_args, **kwargs):
        (Path(kwargs["cwd"]) / topic_filename("Тема")).write_text("too large")

    monkeypatch.setattr(subprocess, "run", create_output)

    with pytest.raises(OutputTooLarge):
        CodexRunner(settings(tmp_path, max_html_bytes=1)).run(workspace, "Тема", "Аудитория", "Контекст")
