# ai_turor

Telegram-бот принимает текст и изображения, уточняет учебную тему и аудиторию через LangChain Deep Agents, затем
запускает Codex CLI со skill `build-interactive-learning-page`. Результат сохраняется в отдельном каталоге задания и
отправляется пользователю как HTML-документ.

## Локальный запуск

Требуются Python 3.11+ и установленный Codex CLI.

1. Создайте виртуальное окружение и установите приложение с dev-зависимостями:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ".[dev]"
   ```

2. Скопируйте `.env.example` в `.env` и заполните как минимум:

   ```env
   TELEGRAM_BOT_TOKEN="..."
   LLM_API_KEY="..."
   LLM_MODEL="gpt-5.4-nano"
   ALLOWED_USER_IDS=[123456789]
   ```

   `LLM_BASE_URL` задаёт OpenAI-совместимый endpoint. `CODEX_MODEL` и `CODEX_THINKING_LEVEL` переопределяют модель и
   уровень reasoning для Codex CLI. Не добавляйте `.env` в Git.

3. Выполните `codex login`, убедитесь, что доступен skill `build-interactive-learning-page`, и запустите приложение:

   ```powershell
   python -m ai_tutor.main
   ```

Codex всегда запускается с `--sandbox workspace-write --ask-for-approval never`. Он может создавать страницу в каталоге
текущего задания, но команды за границей sandbox не получают доступ автоматически. Политика `never` нужна для фонового
бота: вместо ожидания ответа пользователя запрещённая операция сразу завершается ошибкой. Live web search включён
отдельным флагом `--search`; найденные страницы и пользовательские материалы считаются недоверенным контекстом.

На Linux и WSL2 для `workspace-write` требуется `bubblewrap`. Пакет уже установлен в Docker-образе, однако ядро и
AppArmor на VPS должны разрешать создание непривилегированного user namespace. Настройка VPS приведена ниже.

## Автоматические проверки

```bash
python3 -m pip install -e '.[dev]'
pytest -q
```

Тесты покрывают классификацию ошибок Codex, timeout, отсутствие HTML, сбой доставки Telegram, безопасный fallback,
регистрацию глобального Telegram error handler и последовательную обработку сообщений одного чата.

## Развёртывание на чистом VPS

Ниже предполагается Debian/Ubuntu с установленными Docker Engine, Compose plugin и Git. Исходящие HTTPS-соединения к
Telegram, LLM-провайдеру, OpenAI/Codex и источникам, которые пользователь просит обработать, должны быть разрешены.

### 1. Подготовить отдельного пользователя

Один раз от `root` или через `sudo`:

```bash
sudo adduser --disabled-password --gecos "" ai-tutor
sudo usermod -aG docker ai-tutor
su - ai-tutor
```

Членство в группе `docker` даёт широкие права на хосте. Если это неприемлемо, настройте rootless Docker.

### 2. Получить проект и настроить окружение

Все дальнейшие команды выполняются от пользователя `ai-tutor`, без `sudo`:

```bash
git clone <URL_РЕПОЗИТОРИЯ> ~/ai-tutor
cd ~/ai-tutor
cp .env.example .env
chmod 600 .env
```

Заполните `.env`. Для публично доступного бота настоятельно рекомендуется задать `ALLOWED_USER_IDS`. Проверьте
Compose-конфигурацию, не печатая раскрытые значения переменных:

```bash
docker compose config --quiet
```

Не публикуйте вывод `docker compose config`: он может содержать секреты из `.env`.

### 3. Исключить второй polling-процесс

С одним `TELEGRAM_BOT_TOKEN` должен работать ровно один экземпляр бота. Перед запуском проверьте этот VPS:

```bash
docker ps --filter name=ai_tutor --format '{{.ID}} {{.Names}} {{.Status}}'
ps aux | grep '[a]i_tutor.main'
```

Также остановите старый контейнер или локальный процесс на других серверах и компьютерах, если он использует тот же
токен. Иначе Telegram вернёт `Conflict: terminated by other getUpdates request`.

### 4. Подготовить sandbox Codex на VPS

Codex использует `bubblewrap` для Linux sandbox. На Ubuntu 25.04 пакетный `bubblewrap` обычно работает без отдельной
настройки AppArmor. На Ubuntu 24.04 один раз установите и загрузите профиль, рекомендованный OpenAI:

```bash
sudo apt update
sudo apt install apparmor-profiles apparmor-utils
sudo install -m 0644 \
  /usr/share/apparmor/extra-profiles/bwrap-userns-restrict \
  /etc/apparmor.d/bwrap-userns-restrict
sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
```

Не отключайте AppArmor глобально и не добавляйте контейнеру `privileged: true`, `SYS_ADMIN`, `seccomp=unconfined` или
Docker socket. Если политика VPS не позволяет безопасно использовать непривилегированные user namespaces, остановите
развёртывание и вынесите Codex в отдельный непривилегированный worker на хосте или в изолированную VM.

### 5. Собрать образ и авторизовать Codex

Skill копируется в образ из `.codex/skills`. Весь `/home/app/.codex/skills` больше не перекрывается read-only bind
mount, поэтому Codex может устанавливать и обновлять системные skills.

```bash
docker compose build --no-cache bot
docker compose run --rm bot bwrap --version
docker compose run --rm bot codex login --device-auth
```

Откройте показанную ссылку в браузере, войдите в аккаунт и введите код устройства. Авторизация сохраняется в именованном
томе `codex-config`. Затем проверьте установленный CLI и вход:

```bash
docker compose run --rm bot codex exec --help
docker compose run --rm bot codex --sandbox workspace-write --ask-for-approval never exec \
  --ephemeral \
  --skip-git-repo-check \
  "Ответь одним словом: готово"
```

Команда должна завершиться без `401 Unauthorized` и `token_expired`. Если ошибка повторяется, убедитесь, что вход и
сервис запущены из одного каталога и используют один Compose-проект:

```bash
docker volume ls | grep codex-config
docker compose config --volumes
```

### 6. Проверить создание HTML внутри контейнера

Эта проверка использует тот же режим Codex, что и приложение, и должна создать непустой файл в томе данных:

```bash
docker compose run --rm bot sh -lc '
  mkdir -p /app/data/smoke-test &&
  cd /app/data/smoke-test &&
  rm -f smoke-test.html &&
  codex --search --sandbox workspace-write --ask-for-approval never exec \
    --ephemeral --skip-git-repo-check \
    "Use the build-interactive-learning-page skill. Create exactly one self-contained page named smoke-test.html about fractions for grade 5." &&
  test -s smoke-test.html
'
```

Если команда успешна, в выводе не должно быть `bwrap`, `No permissions to create a new namespace`, `Failed to write
file`, `failed to install system skills` или `Read-only file system`.

Дополнительно убедитесь, что Compose не переопределяет безопасный режим:

```bash
docker compose config | grep -E 'privileged|SYS_ADMIN|seccomp|CODEX_SANDBOX'
```

Нормальный результат — пустой вывод. Не публикуйте полный вывод `docker compose config`, поскольку он может содержать
секреты из `.env`.

### 7. Запустить сервис

```bash
docker compose up -d bot
docker compose ps
docker compose logs --no-color --tail=200 bot
```

Контейнер:

- работает от непривилегированного пользователя `app`;
- не получает Docker socket, `privileged: true` или Linux capabilities;
- использует `no-new-privileges` и лимиты 2 CPU, 4 ГБ памяти и 512 процессов;
- хранит SQLite и задания в `app-data`, а конфигурацию и вход Codex — в `codex-config`;
- ограничивает один запуск Codex значением `CODEX_TIMEOUT_SECONDS`;
- последовательно обрабатывает сообщения одного Telegram-чата.

Секреты Telegram, LLM и LangSmith удаляются из окружения дочернего процесса Codex, а сессия запускается как
`--ephemeral` и не сохраняется. `workspace-write` существенно ограничивает последствия промпт-инъекции, но не делает
полученный из интернета контент доверенным. Не размещайте посторонние секреты и данные других приложений в томах бота,
проверяйте сгенерированный HTML перед открытием и ограничивайте пользователей через `ALLOWED_USER_IDS`.

### 8. Выполнить сквозную проверку

Откройте журнал:

```bash
docker compose logs -f bot
```

Последовательно отправьте:

1. Сообщение без аудитории — бот должен задать уточняющий вопрос.
2. Тему и аудиторию — должен появиться статус запуска генерации, затем HTML-документ.
3. Запрос с изображением — должен пройти тот же цикл.

Проверьте последние задания:

```bash
docker compose exec -T bot python3 -c \
  "import sqlite3; c=sqlite3.connect('/app/data/ai_tutor.sqlite3'); print(c.execute('select status,error,updated_at from jobs order by created_at desc limit 10').fetchall())"
```

Итоговый статус успешного запроса — `delivered`. В журнале не должно быть `Conflict`, `401`, `token_expired`, `bwrap`
и ошибок read-only файловой системы.

## Повторное развёртывание и обновление

Перед изменениями сохраните диагностический журнал и проверьте текущий контейнер:

```bash
docker compose ps
docker compose logs --no-color --tail=500 bot > bot-before-update.log
```

После получения новой версии:

```bash
git pull --ff-only
docker compose build --no-cache bot
docker compose run --rm bot codex exec --help
docker compose up -d bot
docker compose logs --no-color --tail=200 bot
```

Если авторизация истекла, повторите `docker compose run --rm bot codex login --device-auth`. Не запускайте
`docker compose down -v`, если хотите сохранить задания и авторизацию: `-v` удаляет оба именованных тома. Обычный
`docker compose down` тома не удаляет.

При миграции со старого развёртывания, где контейнер работал от root, один раз исправьте владельца данных:

```bash
docker compose run --rm --user root bot sh -lc \
  'chown -R app:app /app/data /home/app/.codex'
```

## Диагностика ошибок

### `telegram.error.Conflict`

Другой процесс вызывает `getUpdates` с тем же токеном. Найдите и остановите все лишние контейнеры, systemd-сервисы,
локальные процессы и старые развёртывания. Повторный запуск текущего контейнера сам по себе конфликт не устранит.

### `401 Unauthorized` или `token_expired`

Повторите device login в том же Compose-проекте и снова выполните минимальный `codex exec`. Не удаляйте
`codex-config` после входа.

### `failed to install system skills` или `Read-only file system`

Убедитесь по `docker compose config`, что `/home/app/.codex/skills` не перекрывается bind mount. Пересоберите образ с
`--no-cache`. При полностью новом развёртывании том `codex-config` должен создаваться после сборки образа.

### `bwrap: No permissions to create a new namespace`

Убедитесь, что `bubblewrap` присутствует в свежем образе:

```bash
docker compose build --no-cache bot
docker compose run --rm bot bwrap --version
docker compose run --rm bot bwrap --ro-bind / / /bin/true
```

Если вторая команда завершается ошибкой namespace, проверьте версию ОС и ограничения AppArmor на хосте:

```bash
cat /etc/os-release
sysctl kernel.unprivileged_userns_clone 2>/dev/null || true
sysctl kernel.apparmor_restrict_unprivileged_userns 2>/dev/null || true
sudo aa-status
```

На Ubuntu 24.04 загрузите профиль из шага 4 и повторите smoke test. Не устраняйте ошибку включением
`danger-full-access`, привилегированного контейнера или глобальным отключением AppArmor: это убирает техническую границу,
которая ограничивает последствия вредоносного запроса или промпт-инъекции.

### `telegram.error.NetworkError: Bad Gateway`

Это обычно временная ошибка Telegram API. Polling использует штатное восстановление библиотеки, а отправка готового
документа повторяется до трёх раз с задержкой. До подтверждения доставки HTML остаётся на диске, а после исчерпания
попыток задание получает `telegram_delivery_failed`; файл удаляется только по истечении `RETENTION_HOURS`.

### Категории ошибок в SQLite и журнале

Приложение записывает безопасные категории без токенов и полного пользовательского запроса:

- `codex_auth_failed` — истёк или отсутствует вход Codex;
- `codex_sandbox_failed` — ошибка sandbox/namespace;
- `codex_timeout` — превышен `CODEX_TIMEOUT_SECONDS`;
- `codex_output_missing` — Codex завершился, но HTML не создан;
- `codex_execution_failed` — другая ошибка процесса Codex;
- `codex_unexpected_error` — непредвиденная ошибка интеграции с Codex;
- `file_too_large` — HTML превысил `MAX_HTML_BYTES`;
- `telegram_delivery_failed` — Telegram не подтвердил доставку документа.

Каждая ошибка генерации журналируется с `job_id`, workspace и категорией. Глобальный Telegram error handler отдельно
регистрирует временные сетевые и прочие ошибки обновлений без аварийного завершения приложения.

Справка: [sandbox и approvals в официальной документации OpenAI](https://learn.chatgpt.com/docs/sandboxing) и
[актуальные флаги Codex CLI](https://learn.chatgpt.com/docs/developer-commands?surface=cli).
