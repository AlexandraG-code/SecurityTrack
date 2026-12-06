# SecurityTrack

Трекер задач по устранению уязвимостей.

| Папка | Содержимое |
| --- | --- |
| `frontend/` | React, TypeScript, Zustand, Axios и Ant Design |
| `backend/` | FastAPI, PostgreSQL, миграции Alembic и тесты |
| `deploy/` | Docker Compose, образы фронтенда и API, конфигурация Nginx |

## Запуск

Из корня репозитория запустите весь стек через Docker Compose.

```sh
docker compose -f deploy/docker-compose.yml up --build -d
```

- Интерфейс — [127.0.0.1:8080](http://127.0.0.1:8080/)
- Swagger UI — [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Схема OpenAPI — [127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

Зарегистрируйтесь и войдите в аккаунт. На странице задач можно создавать, редактировать и удалять задачи, а также фильтровать их по статусу, приоритету и сроку. Если при создании срок не указан, API рассчитывает его по приоритету.

Настройки Compose можно переопределить в `deploy/.env` по примеру `deploy/.env.example`.

Чтобы поднять только интерфейс, добавьте `frontend` в конец команды запуска. Форма входа откроется сразу, а вход и регистрация станут доступны после запуска API.

## Локальная разработка бэкенда

Поднимите PostgreSQL и Redis из корня репозитория.

```sh
docker compose -f deploy/docker-compose.yml up -d --wait db redis
```

Создайте `backend/.env` по примеру `backend/.env.example` и задайте собственный `JWT_SECRET` длиной от 32 символов. Если вы меняли параметры PostgreSQL в Compose, используйте те же учётные данные в `DATABASE_URL`.

Из каталога `backend/` с активированным виртуальным окружением Python 3.14:

```sh
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn src.main:app --reload --port 8001
```

Swagger локального API доступен на [127.0.0.1:8001/docs](http://127.0.0.1:8001/docs). Укажите `API_PROXY_TARGET=http://127.0.0.1:8001` в `frontend/.env.local` и перезапустите Vite, чтобы он использовал локальный API.

## Примеры запросов к API

Примеры рассчитаны на Docker Compose и Bash с `curl` и `jq`. При локальном запуске API используйте порт 8001.

```bash
API=http://127.0.0.1:8000

curl --fail-with-body --json '{"email":"user@example.com","password":"demo-password-123","name":"Demo User"}' \
  "$API/auth/register"

TOKEN=$(curl --fail-with-body --silent --show-error \
  --json '{"email":"user@example.com","password":"demo-password-123"}' \
  "$API/auth/login" | jq --exit-status --raw-output '.access_token')

curl --fail-with-body -H "Authorization: Bearer $TOKEN" "$API/auth/profile"

TASK_ID=$(curl --fail-with-body --silent --show-error -H "Authorization: Bearer $TOKEN" \
  --json '{"title":"Update a dependency","description":"Review and apply the update","priority":"high"}' \
  "$API/tasks" | jq --exit-status --raw-output '.id')

curl --fail-with-body -H "Authorization: Bearer $TOKEN" "$API/tasks?priority=high&limit=5&offset=0"
curl --fail-with-body -H "Authorization: Bearer $TOKEN" "$API/tasks/$TASK_ID"
curl --fail-with-body -X PUT -H "Authorization: Bearer $TOKEN" \
  --json '{"status":"in_progress"}' "$API/tasks/$TASK_ID"
curl --fail-with-body -X DELETE -H "Authorization: Bearer $TOKEN" "$API/tasks/$TASK_ID"
```

Для первого администратора зарегистрируйте отдельную учётную запись, например `admin@example.com`. Владелец базы может назначить ей роль командой ниже из корня проекта. Подставьте адрес зарегистрированного пользователя.

```sh
docker compose -f deploy/docker-compose.yml exec db sh -c 'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

```sql
UPDATE users SET role = 'ADMIN' WHERE email = 'admin@example.com';
```

Войдите как администратор и сохраните его токен в `ADMIN_TOKEN`. В `USER_ID` передайте идентификатор другого пользователя из списка.

```bash
curl --fail-with-body -H "Authorization: Bearer $ADMIN_TOKEN" "$API/admin/users"
curl --fail-with-body -X PUT -H "Authorization: Bearer $ADMIN_TOKEN" \
  --json '{"role":"ADMIN"}' "$API/admin/users/$USER_ID/role"
```

## Уведомления

После сохранения задачи API ставит уведомление владельцу в очередь Redis. Воркера Celery запускает Docker Compose. По умолчанию в журнале воркера можно увидеть получателя и тему письма.

```sh
docker compose -f deploy/docker-compose.yml logs -f worker
```

Для доставки писем задайте `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` и учётные данные SMTP в `deploy/.env`. Письмо содержит название задачи, приоритет и срок исправления.

## Фронтенд и OpenAPI

`frontend/src` организован по Feature-Sliced Design. Слои `app`, `pages`, `widgets`, `features`, `entities` и `shared` используют публичные экспорты слайсов. Компонент и его SCSS-модуль лежат в одноимённой папке, например `TaskEditor/TaskEditor.tsx` и `TaskEditor/TaskEditor.module.scss`.

Orval генерирует Axios-клиент и TypeScript-типы для авторизации и задач по схеме FastAPI. Результат хранится в `frontend/src/shared/api/generated/`. CI проверяет, совпадает ли он с актуальной схемой. Фронтенд общается с бэкендом через HTTP по `/api`.

Чтобы обновить клиент после изменений API, запустите бэкенд с актуальным кодом и выполните из `frontend/` команды ниже.

```sh
npm ci
npm run generate:api
npm run build
```

Для генерации без запущенного сервера экспортируйте схему командой `python export_openapi.py` из `backend/` и укажите путь к JSON через переменную окружения `OPENAPI_INPUT`.

Для разработки интерфейса используйте `npm run dev` в `frontend/`. Страница входа открывается и без запущенного API. Vite передаёт запросы `/api` на `http://127.0.0.1:8000`. Адрес можно изменить через `API_PROXY_TARGET` в `frontend/.env.local`.

## Тесты бэкенда

Из `backend/` с Python 3.14 и запущенным Docker Engine:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

## Ограничения

- Токен действует 30 минут по умолчанию. После истечения срока требуется повторный вход. Число попыток входа сейчас не ограничено.
- При недоступной очереди задача сохраняется, а ошибка публикации уведомления записывается в лог.
- Локальные настройки Compose содержат демонстрационные значения. Для внешнего окружения задайте собственный пароль PostgreSQL и JWT-секрет.
- Проект использует Python 3.14 и версии библиотек из `backend/requirements.txt`. Пароли хешируются напрямую через `bcrypt`.
