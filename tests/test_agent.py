from ai_tutor.agent import GENERATION_FAILED, SYSTEM_PROMPT, TelegramDeepAgent
from ai_tutor.config import Settings
from ai_tutor.codex_runner import CodexRunError, topic_filename
from ai_tutor.service import EMPTY_REQUEST, IncomingImage
from ai_tutor.storage import Store


class Message:
    def __init__(self, content):
        self.content = content


class FakeAgent:
    def __init__(self, action):
        self.action = action
        self.payload = None

    def invoke(self, payload):
        self.payload = payload
        return {"messages": [Message(self.action())]}


class FakeRunner:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def run(self, workspace, request, audience, context):
        self.calls.append((workspace, request, audience, context))
        if self.error:
            raise self.error
        output = workspace / topic_filename(request)
        output.write_text("ok")
        return output


def settings(tmp_path):
    return Settings(
        telegram_bot_token="token",
        database_path=tmp_path / "state.sqlite",
        workspace_root=tmp_path / "jobs",
        llm_api_key="key",
        llm_model="model",
    )


def test_empty_message_is_rejected_without_invoking_agent(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    agent = TelegramDeepAgent(store, settings(tmp_path), agent_factory=lambda _tool: None)

    assert agent.receive(1, "  ").text == EMPTY_REQUEST


def test_system_prompt_requires_topic_before_audience():
    topic_rule = "Если тема неясна"
    audience_rule = "Если тема ясна, но аудитория неясна"

    assert topic_rule in SYSTEM_PROMPT
    assert audience_rule in SYSTEM_PROMPT
    assert SYSTEM_PROMPT.index(topic_rule) < SYSTEM_PROMPT.index(audience_rule)


def test_system_prompt_forbids_markdown_in_user_messages():
    assert "без Markdown-форматирования" in SYSTEM_PROMPT


def test_agent_question_and_conversation_are_preserved(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    calls = []

    def factory(_tool):
        answer = "Для какого класса подготовить страницу?"
        fake = FakeAgent(lambda: answer)
        calls.append(fake)
        return fake

    agent = TelegramDeepAgent(store, settings(tmp_path), agent_factory=factory)
    reply = agent.receive(1, "Объясни дроби")

    assert reply.text == "Для какого класса подготовить страницу?"
    assert "Объясни дроби" in store.pending_request(1)
    assert "Для какого класса" in store.pending_request(1)
    assert "Пользователь: Объясни дроби" in calls[0].payload["messages"][0]["content"]


def test_agent_calls_codex_and_returns_document(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    runner = FakeRunner()

    def factory(tool):
        return FakeAgent(lambda: (tool("Обыкновенные дроби", "5 класс"), "Страница готова.")[1])

    agent = TelegramDeepAgent(store, settings(tmp_path), runner=runner, agent_factory=factory)
    reply = agent.receive(42, "Дроби для 5 класса")

    assert reply.text == "Страница готова."
    assert reply.document == runner.calls[0][0] / topic_filename("Обыкновенные дроби")
    assert runner.calls[0][1:3] == ("Обыкновенные дроби", "5 класс")
    assert store.jobs_with_status("ready")[0].id == reply.job_id
    assert store.pending_request(42) is None


def test_agent_notifies_user_before_starting_codex(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    events = []

    class OrderedRunner(FakeRunner):
        def run(self, workspace, request, audience, context):
            events.append("codex")
            return super().run(workspace, request, audience, context)

    def factory(tool):
        return FakeAgent(lambda: (tool("Тема", "Аудитория"), "Готово")[1])

    agent = TelegramDeepAgent(
        store,
        settings(tmp_path),
        runner=OrderedRunner(),
        agent_factory=factory,
    )
    agent.receive(
        1,
        "Тема для аудитории",
        on_generation_started=lambda: events.append("notification"),
    )

    assert events == ["notification", "codex"]


def test_image_is_kept_across_clarification_and_passed_to_codex(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    runner = FakeRunner()
    call_number = 0

    def factory(tool):
        nonlocal call_number
        call_number += 1
        if call_number == 1:
            return FakeAgent(lambda: "Для какого уровня?")
        return FakeAgent(lambda: (tool("Строение клетки", "7 класс"), "Готово.")[1])

    agent = TelegramDeepAgent(store, settings(tmp_path), runner=runner, agent_factory=factory)
    first = agent.receive(1, "Используй эту схему", (IncomingImage("cell.png", b"image"),))
    workspace = store.pending_workspace(1)
    second = agent.receive(1, "Для 7 класса")

    assert first.document is None
    assert second.document == workspace / topic_filename("Строение клетки")
    assert (workspace / "context_image_1.png").read_bytes() == b"image"
    assert "context_image_1.png" in runner.calls[0][3]


def test_codex_failure_is_reported_and_job_is_failed(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    runner = FakeRunner(RuntimeError("boom"))

    def factory(tool):
        return FakeAgent(lambda: (tool("Тема", "Аудитория"), "ignored")[1])

    agent = TelegramDeepAgent(store, settings(tmp_path), runner=runner, agent_factory=factory)
    reply = agent.receive(1, "Тема для аудитории")

    assert reply.text == GENERATION_FAILED
    assert reply.document is None
    assert store.jobs_with_status("failed")[0].error == "codex_unexpected_error"


def test_codex_failure_category_and_context_are_logged(tmp_path, caplog):
    store = Store(tmp_path / "state.sqlite")
    runner = FakeRunner(CodexRunError("codex_auth_failed"))

    def factory(tool):
        return FakeAgent(lambda: (tool("Тема", "Аудитория"), "ignored")[1])

    agent = TelegramDeepAgent(store, settings(tmp_path), runner=runner, agent_factory=factory)
    with caplog.at_level("ERROR", logger="ai_tutor.agent"):
        agent.receive(1, "Тема для аудитории")

    job = store.jobs_with_status("failed")[0]
    assert job.error == "codex_auth_failed"
    assert f"job_id={job.id}" in caplog.text
    assert f"workspace={job.workspace}" in caplog.text
    assert "category=codex_auth_failed" in caplog.text


def test_delivery_status_can_be_updated(tmp_path):
    store = Store(tmp_path / "state.sqlite")
    runner = FakeRunner()

    def factory(tool):
        return FakeAgent(lambda: (tool("Тема", "Аудитория"), "Готово")[1])

    agent = TelegramDeepAgent(store, settings(tmp_path), runner=runner, agent_factory=factory)
    reply = agent.receive(1, "Тема для аудитории")
    agent.mark_delivered(reply.job_id)

    assert store.jobs_with_status("delivered")[0].id == reply.job_id
