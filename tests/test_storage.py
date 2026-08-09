import sqlite3
from concurrent.futures import ThreadPoolExecutor

from ai_tutor.storage import Store


def test_store_can_be_used_by_agent_thread(tmp_path):
    store = Store(tmp_path / "state.sqlite")

    with ThreadPoolExecutor(max_workers=1) as executor:
        executor.submit(store.remember_request, 1, "Запрос").result()

    assert store.pending_request(1) == "Запрос"


def test_existing_database_is_migrated_for_source_context(tmp_path):
    database = tmp_path / "state.sqlite"
    connection = sqlite3.connect(database)
    connection.executescript("""
        CREATE TABLE conversations (
          chat_id INTEGER PRIMARY KEY, request TEXT NOT NULL
        );
        CREATE TABLE jobs (
          id TEXT PRIMARY KEY, chat_id INTEGER NOT NULL, request TEXT NOT NULL,
          audience TEXT, status TEXT NOT NULL, workspace TEXT, error TEXT,
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
    """)
    connection.close()

    store = Store(database)
    workspace = tmp_path / "job"
    workspace.mkdir()
    store.remember_request(1, "Запрос", workspace)
    store.create_job(1, "Тема", "Аудитория", workspace, "https://example.com/source")

    assert store.pending_workspace(1) == workspace
    assert store.jobs_with_status("queued")[0].context == "https://example.com/source"
