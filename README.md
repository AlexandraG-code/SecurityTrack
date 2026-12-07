# SecurityTrack

Трекер задач по устранению уязвимостей.

| Путь | Содержимое |
| --- | --- |
| `frontend/` | React, TypeScript, Zustand, Axios, Ant Design, Dockerfile и конфигурация Nginx |
| `backend/` | FastAPI, миграции Alembic, тесты и Dockerfile для API и воркера Celery |
| `docker-compose.yml` | Конфигурация запуска всего стека |

## Запуск

Для обоих вариантов нужен запущенный Docker с командой `docker compose`. Все команды запуска выполняйте из корня репозитория.

### Локально

Для первого запуска достаточно одной команды. Compose соберёт образы приложения, поднимет PostgreSQL и Redis, а FastAPI применит миграции Alembic при запуске. Для этого сценария уже заданы демонстрационные значения JWT и пароля PostgreSQL.

```sh
docker compose up -d
```

- Интерфейс — [127.0.0.1:8080](http://127.0.0.1:8080/)
- Swagger UI — [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Схема OpenAPI — [127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

Зарегистрируйтесь и войдите в аккаунт. На странице задач можно создавать, редактировать и удалять задачи, а также фильтровать их по статусу, приоритету и сроку. Если при создании срок не указан, API рассчитывает его по приоритету.

Настройки Compose можно переопределить в `.env` в корне проекта по примеру `.env.example`.

Чтобы поднять только интерфейс, добавьте `frontend` в конец команды запуска. Форма входа откроется сразу, а вход и регистрация станут доступны после запуска API.

### На сервере

1. Скопируйте шаблон в `.env` в корне проекта. Команды ниже рассчитаны на Linux и первое развёртывание.

   ```sh
   umask 077
   cp -n .env.example .env
   ```

2. Дважды выполните `openssl rand -hex 32`. Первое значение запишите в `POSTGRES_PASSWORD`, второе в `JWT_SECRET`. Пароль PostgreSQL используется при создании базы. JWT-секрет подписывает токены входа. Сохраните оба значения между перезапусками. При смене JWT-секрета пользователям потребуется войти заново.

3. Для первого администратора заполните в том же `.env` переменные `BOOTSTRAP_ADMIN_EMAIL` и `BOOTSTRAP_ADMIN_PASSWORD`. Укажите свободный email и отдельный пароль. Его можно сгенерировать командой `openssl rand -hex 24`. После миграций бэкенд создаст аккаунт с ролью `ADMIN` до начала приёма запросов.

4. Соберите образы и дождитесь готовности сервисов.

   ```sh
   docker compose up -d --build --wait
   docker compose ps
   curl -fsS http://127.0.0.1:8000/health
   ```

   PostgreSQL хранит данные в томе `pgdata`. Команда `docker compose down` сохраняет том, а флаг `-v` удаляет его вместе с данными.

5. Для доступа по домену настройте на сервере HTTPS-прокси на `http://127.0.0.1:8080`. Направьте на него все пути домена, включая `/api/`, без изменения пути. Встроенный Nginx передаст запросы к API в FastAPI. Если в `.env` указан другой `FRONTEND_PORT`, используйте его в адресе прокси. Compose публикует порты только на `127.0.0.1` сервера.

   Для доступа без домена запустите SSH-туннель со своего компьютера. Подставьте имя пользователя и адрес сервера.

   ```sh
   ssh -N -L 18080:127.0.0.1:8080 -L 18000:127.0.0.1:8000 user@server
   ```

   Пока туннель открыт, интерфейс доступен на [localhost:18080](http://localhost:18080/), а Swagger на [localhost:18000/docs](http://localhost:18000/docs).

## Локальная разработка бэкенда

Поднимите PostgreSQL и Redis из корня репозитория.

```sh
docker compose up -d --wait db redis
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

## Управление пользователями

При регистрации аккаунт получает роль `USER`. После входа текущая роль отображается в шапке. У администратора там доступна кнопка «Пользователи», которая открывает список аккаунтов и позволяет менять роли других пользователей.

Первый администратор создаётся бэкендом из `BOOTSTRAP_ADMIN_EMAIL` и `BOOTSTRAP_ADMIN_PASSWORD`. Для уже запущенного локального проекта укажите обе переменные в корневом `.env` и выполните `docker compose up -d --build --wait app`. После входа откройте «Пользователи». Повторный запуск сохраняет пароль существующего администратора. Если email уже занят аккаунтом `USER`, укажите свободный адрес.

После успешного входа можно удалить обе переменные из `.env` и выполнить `docker compose up -d --wait app`. Аккаунт останется в PostgreSQL.

Для управления через API сохраните токен администратора в `ADMIN_TOKEN`. В `USER_ID` передайте идентификатор другого пользователя из списка.

```bash
curl --fail-with-body -H "Authorization: Bearer $ADMIN_TOKEN" "$API/admin/users"
curl --fail-with-body -X PUT -H "Authorization: Bearer $ADMIN_TOKEN" \
  --json '{"role":"ADMIN"}' "$API/admin/users/$USER_ID/role"
```

## Уведомления

После сохранения задачи API ставит уведомление владельцу в очередь Redis. Воркера Celery запускает Docker Compose. По умолчанию в журнале воркера можно увидеть получателя и тему письма.

```sh
docker compose logs -f worker
```

Для доставки писем задайте `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` и учётные данные SMTP в `.env` в корне проекта. Письмо содержит название задачи, приоритет и срок исправления.

## Фронтенд и OpenAPI

`frontend/src` организован по Feature-Sliced Design. Слои `app`, `pages`, `widgets`, `features`, `entities` и `shared` используют публичные экспорты слайсов. Компонент и его SCSS-модуль лежат в одноимённой папке, например `TaskEditor/TaskEditor.tsx` и `TaskEditor/TaskEditor.module.scss`.

Orval генерирует Axios-клиент и TypeScript-типы для авторизации, задач и управления пользователями по схеме FastAPI. Результат хранится в `frontend/src/shared/api/generated/`. CI проверяет, совпадает ли он с актуальной схемой. Фронтенд общается с бэкендом через HTTP по `/api`.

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
- Проект использует Python 3.14 и версии библиотек из `backend/requirements.txt`. Пароли хешируются напрямую через `bcrypt`.
