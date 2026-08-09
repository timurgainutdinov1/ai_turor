# ai_turor

Telegram-бот передаёт каждое текстовое сообщение или изображение агенту LangChain Deep Agents. Агент ведёт
уточняющий диалог, определяет учебную тему и аудиторию, после чего вызывает инструмент `run_codex`. Инструмент
запускает `codex exec` в изолированной рабочей папке и возвращает пользователю готовый HTML-файл с именем, сформированным из темы.

## Локальный запуск

1. Установите зависимости:

   ```powershell
   pip install -e .[dev]
   ```

2. Скопируйте `.env.example` в `.env` и заполните `TELEGRAM_BOT_TOKEN`, `LLM_API_KEY` и `LLM_MODEL`.
   `LLM_BASE_URL` позволяет использовать OpenAI-совместимый провайдер.
   Чтобы ограничить доступ к боту, перечислите Telegram ID пользователей в `ALLOWED_USER_IDS`, например `[123, 456]`.

3. Авторизуйте установленный Codex CLI командой `codex login` и убедитесь, что доступен skill
   `build-interactive-learning-page`.

4. Запустите приложение:

   ```powershell
   python -m ai_tutor.main
   ```

Codex запускается командой `codex --search exec --sandbox workspace-write --skip-git-repo-check`. Для каждого диалога
создаётся отдельный каталог в `WORKSPACE_ROOT`; приложенные изображения сохраняются туда и передаются Codex как начальный ввод.
Модель и уровень thinking можно задать в `.env` через `CODEX_MODEL` и `CODEX_THINKING_LEVEL` соответственно. Например:

```env
CODEX_MODEL="gpt-5.4"
CODEX_THINKING_LEVEL="high"
```

## Проверки

```powershell
pytest
```

## Docker Compose

Для VPS рекомендуется выделить отдельного пользователя, например `ai-tutor`. Первоначальную
настройку Docker выполните с административными правами, а сборку, авторизацию Codex и запуск
приложения — уже от имени этого пользователя:

```bash
# Выполняется один раз от root или через sudo.
sudo adduser --disabled-password --gecos "" ai-tutor
sudo usermod -aG docker ai-tutor

# Начните новую сессию пользователя, чтобы применилось членство в группе docker.
su - ai-tutor
```

Пользователь `ai-tutor` должен иметь права на каталог с клонированным проектом. Все следующие
команды выполняйте от его имени и без `sudo`:

```bash
git clone <URL_РЕПОЗИТОРИЯ> ~/ai-tutor
cd ~/ai-tutor
cp .env.example .env
# Заполните .env и проверьте конфигурацию.
docker compose config --quiet
```

Приложение работает одним сервисом: Deep Agent и Codex CLI находятся в контейнере `bot`.
Сам контейнер запускается от непривилегированного пользователя `app`; пользователь VPS не
передаётся внутрь контейнера и не нуждается в ручной настройке UID/GID.

После сборки образа авторизуйте Codex. На VPS или другом сервере без графического интерфейса
используйте вход по коду устройства:

```bash
docker compose build
docker compose run --rm bot codex login --device-auth
```

Откройте показанную в терминале ссылку в браузере, войдите в аккаунт и введите одноразовый код.
После авторизации выполните тестовый запуск:

```bash
docker compose run --rm bot codex exec \
  --skip-git-repo-check \
  "Ответь одним словом: готово"
```

Если Codex возвращает `401 Unauthorized` или
`Missing bearer or basic authentication in header`, авторизация отсутствует или не сохранилась
в томе `codex-config`. Повторите команду `codex login --device-auth`.

После успешного теста запустите сервис и откройте его логи:

```bash
docker compose up -d
docker compose logs -f bot
```

Том `app-data` хранит SQLite и результаты, а `codex-config` — авторизацию Codex пользователя
`app` внутри контейнера. Не запускайте `docker compose down -v`, если эти данные нужно сохранить:
команда удаляет оба именованных тома, в том числе `codex-config`. После изменения `.env`
перезапустите сервис командой `docker compose up -d`.

Если это обновление существующего развёртывания, где контейнер запускался от root, один раз
перед `docker compose up -d` переназначьте владельца данных:

```bash
docker compose run --rm --user root bot sh -c \
  'chown -R app:app /app/data && find /home/app/.codex -mindepth 1 -maxdepth 1 ! -name skills -exec chown -R app:app {} +'
```

Членство пользователя в группе `docker` даёт широкие права над Docker. Если требуется более
строгая изоляция, используйте rootless Docker вместо системного Docker socket.
