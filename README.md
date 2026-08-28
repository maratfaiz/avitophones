# AvitoPhones (PhoneScout) — backend

Бэкенд сервиса анализа объявлений Авито для перекупов телефонов: асинхронный
сбор объявлений с дедупликацией, «Price Engine» (Market Price → Expected
Sale Price → Maximum Buy Price → Deal Score → Liquidity Score), двухуровневая
проверка IMEI, эвристический анализ текста объявления на риски, JWT-аутентификация
с ролями user/admin, подписки на Telegram/email-уведомления, биллинг-заглушка,
админ-панель, rate limiting и полный REST API с автогенерируемой OpenAPI-схемой.

## Executive Summary

Сервис построен как монолитный backend на **FastAPI + PostgreSQL + Celery/Redis**
(Python выбран, а не Node.js/TypeScript, из-за более прямой интеграции с
будущими ML-компонентами — анализ фото объявлений, классификация рисков —
и потому что весь прототип фронтенда уже описывает предметную область в
терминах, которые естественно ложатся на Pydantic-модели и SQLAlchemy).
Источник объявлений спрятан за интерфейсом `ListingProvider` (Strategy):
по умолчанию используется детерминированный `MockProvider`, реальные
интеграции (`RestAppProvider`, `ApifyProvider`) и явно нерабочий
`AvitoOfficialProvider` (у Авито нет публичного API поиска чужих объявлений)
подключаются через конфиг `LISTING_PROVIDER` без изменения вызывающего кода.
Все тяжёлые и внешние операции — сбор объявлений, расчёт чек-листа/цен,
IMEI-проверки, рассылка уведомлений — вынесены в Celery-задачи, поэтому HTTP
API остаётся быстрым и синхронным везде, где это не противоречит здравому
смыслу (сам поиск/листинг не требует авторизации, чтобы страницы результатов
открывались сразу, как в прототипе интерфейса).

Ключевое расчётное ядро — «Price Engine» (`app/services/price_engine.py`):
для каждого объявления вычисляется взвешенная медианная рыночная цена
(вес зависит от давности, региона, объёма памяти и состояния — как и
требовалось), из неё — ожидаемая цена продажи и максимальная цена закупки, и
итоговый Deal Score, комбинирующий ROI и Liquidity Score (последний —
эвристика по популярности модели и отклонению цены от рынка, поскольку
данных о реальном времени продажи конкурентов нет). Все коэффициенты вынесены
в `app/config.py`/`.env`, а не зашиты в код. Расчёт можно получить как по
одному объявлению (`GET /api/v1/deal/{id}`), так и пакетно (CSV-экспорт в
админ-панели).

Всё, что явно допускалось техзаданием оставить заглушкой (реальный биллинг-
провайдер, ML-анализ фотографий, официальный Avito API, Apify-актор,
Terraform-развёртывание), реализовано как честный интерфейс с рабочим
контрактом и явным `NotImplementedError`/логированием вместо тихого обмана —
см. раздел «Известные ограничения» внизу.

## Стек

- **API**: FastAPI + Pydantic v2, синхронный SQLAlchemy 2.0
- **БД**: PostgreSQL (продакшн) / SQLite (тесты — тот же код, без Docker)
- **Миграции**: Alembic (`0001_initial`, `0002_auth_price_engine_imei`)
- **Очередь**: Celery + Redis (брокер/result backend); отдельный Redis DB
  под короткоживущий кэш результатов поиска
- **Аутентификация**: JWT (`pyjwt`), пароли — `bcrypt`, роли `user`/`admin`
- **Тесты**: pytest, `CELERY_TASK_ALWAYS_EAGER=true` — весь асинхронный
  пайплайн (сбор, проверки, IMEI, уведомления) прогоняется синхронно без
  поднятия Postgres/Redis
- **CI/CD**: GitHub Actions — lint → test → migration check → build → deploy
  (`:dev`-образ в GHCR)

## Архитектура

```mermaid
flowchart LR
    Client[Клиент / фронтенд] -->|REST + JWT| API[FastAPI]
    API --> DB[(PostgreSQL)]
    API -->|.delay| Broker[(Redis: broker)]
    API -->|search cache| Cache[(Redis: cache)]
    Beat[Celery beat] -->|dispatch_active_filters| Broker
    Beat -->|dispatch_notifications| Broker
    Broker --> Worker[Celery worker]
    Worker -->|run_collection_job| Provider[Provider: Mock/RestApp/Apify]
    Worker -->|upsert по avito_id| DB
    Worker -->|check_listing + Price Engine| DB
    Worker -->|run_imei_check tier1/tier2| ImeiProvider[IMEI provider: Mock/imei.org]
    Worker -->|Telegram/email| Sender[NotificationSender]
```

Источник данных абстрагирован интерфейсом `ListingProvider`
(`app/collectors/base.py`) — реальный скрейпинг avito.ru нарушает Условия
использования и robots.txt:

| Provider | Статус | Когда включать |
|---|---|---|
| `MockProvider` | рабочий, детерминированный | по умолчанию (dev/CI/демо) |
| `RestAppProvider` | рабочий скелет + тест парсера | `LISTING_PROVIDER=restapp` + `RESTAPP_API_KEY` |
| `ApifyProvider` | явная заглушка (`NotImplementedError`) | нужен реальный Apify actor run |
| `AvitoOfficialProvider` | намеренно нерабочий | у Авито нет публичного API поиска чужих объявлений |

## Модель данных (ER, ключевые сущности)

```mermaid
erDiagram
    Users ||--o{ SavedFilters : owns
    Users ||--o{ Alerts : subscribes
    Users ||--o| Subscriptions : has
    Users ||--o{ ImeiChecks : requests
    Sellers ||--o{ Listings : posts
    Listings ||--o{ PriceHistory : tracks
    Listings ||--o| ListingChecks : evaluated_by
    SavedFilters ||--o{ Alerts : triggers
```

- **Users** — email/пароль (bcrypt), роль `user`/`admin`, настройки
  уведомлений (email/Telegram, частота, согласие — FZ-152/GDPR).
- **Listings** — `avito_id` уникален (ключ дедупликации), плюс `brand`,
  `condition_key` (excellent/good/fair/parts — как в чек-листе фронтенда),
  `status` (active/reserved/removed).
- **ListingChecks** — синхронный чек-лист/скоринг (`app/services/evaluation.py`,
  формулы «max_buy_price/expected_profit» как MVP-версия расчёта).
- **Subscriptions** — план/статус биллинга.
- **ImeiChecks** — `tier` (free/paid), `status`, `result` (JSON: tier1
  heuristic + опционально tier2 от провайдера).
- **SavedFilters / Alerts** — сохранённые поиски и подписки на уведомления
  (`consent`, `last_notified_at` — использует `Celery beat`).

## Price Engine

`GET /api/v1/deal/{id}` пересчитывает на лету (для одного объявления это
дёшево); `GET /api/v1/admin/listings/export.csv` — пакетно:

```
market_price        = взвешенная медиана цен сравнимых активных объявлений
                       (та же модель; вес = recency × region × memory × condition)
expected_sale_price  = market_price × EXPECTED_SALE_FACTOR         (по умолчанию 0.97)
maximum_buy_price    = expected_sale_price − repair_cost − desired_profit
roi                  = (expected_sale_price − price − repair_cost) / price
liquidity_score      = base(популярная модель? 70 : 40) + bonus(до +30 за цену ниже рынка)
deal_score           = clamp( W_roi·roi[-100..100] + W_liquidity·liquidity, 0..100 )
                        capped ≤ 20 при критическом риске (iCloud-блок, вода, «не работает»)
```

Все коэффициенты — в `app/config.py` / `.env`
(`EXPECTED_SALE_FACTOR`, `REPAIR_COST_DEFAULT`, `DESIRED_PROFIT_DEFAULT`,
`DEAL_SCORE_WEIGHT_ROI`, `DEAL_SCORE_WEIGHT_LIQUIDITY`, `*_LIQUIDITY_BASE`).

## Анализ текста/фото объявления

`app/services/text_risk.py::KeywordTextAnalyzer` — regex/keyword-правила по
описанию объявления, возвращают метки `risk:WaterDamage`, `risk:Cracked`,
`risk:ActivationLock`, `risk:NoBox`, `risk:ScreenReplaced`, `risk:NotWorking`
и вероятную причину низкой цены (`reason:QuickSale`, `reason:Relocating`,
`reason:UpgradedPhone`, `reason:NeedsMoney`). Оба анализатора (текст и фото)
оформлены как `Protocol`-интерфейсы — `TextAnalyzer`/`ImageAnalyzer` — чтобы
позже подставить ML-модель вместо правил без изменения вызывающего кода.
`app/services/image_risk.py::PlaceholderImageAnalyzer` — явная заглушка
(computer vision не подключён), возвращает `status="not_implemented"`, а не
выдуманный результат.

## IMEI-проверки (двухуровневые)

1. **Tier 1 (бесплатно, мгновенно)** — формат (15 цифр) + контрольная сумма
   Luhn (`app/services/imei_engine.py`) — реальный алгоритм, не заглушка.
2. **Tier 2 (платно)** — вызывается автоматически, если tier 1 не прошёл
   Luhn-проверку, либо если пользователь явно запросил `force_paid_tier`.
   Провайдер — `ImeiProvider` Strategy: `MockImeiProvider` (по умолчанию,
   детерминированный) или `ImeiOrgProvider` (скелет реального HTTP-вызова,
   `IMEI_PROVIDER=imei_org` + `IMEI_ORG_API_KEY`).
3. **Контроль бюджета**: не более `IMEI_REQUESTS_PER_HOUR` платных вызовов в
   час (считается по `imei_checks.completed_at`); при превышении задача
   ретраится с backoff вместо немедленного вызова платного API.

`POST /api/v1/imei-check/request` → `202` с записью в статусе `pending`,
после отработки очереди (в dev/тестах — синхронно) — `completed`/`failed`.

## Аутентификация, роли, биллинг, уведомления

- **JWT**: `POST /api/v1/user/register` / `login` возвращают
  `{access_token, user}`; защищённые эндпоинты ждут `Authorization: Bearer …`.
  Поиск/листинг/детали объявления/цены — публичны (как «общедоступные функции»
  в исходном ТЗ), остальное требует токена; `/api/v1/admin/*` — роль `admin`.
- **Биллинг**: `GET /api/v1/billing/status`, `POST /api/v1/billing/webhook` —
  через `BillingProvider` Strategy (`NullBillingProvider` — placeholder,
  который просто доверяет полям вебхука; реальный Stripe/Paddle/ЮKassa
  подключается заменой одного класса).
- **Уведомления**: `POST /api/v1/subscribe-notifications` требует явного
  `consent: true` (FZ-152/GDPR). `Celery beat` каждые
  `NOTIFICATION_CHECK_INTERVAL_SECONDS` находит новые объявления по каждому
  активному подписанному фильтру и шлёт через `NotificationSender`
  (`TelegramSender` — реальный вызов Bot API, если задан `TELEGRAM_BOT_TOKEN`,
  иначе лог вместо отправки; `EmailSender` — пока только лог).

## Rate limiting и соответствие FZ-152/GDPR

- `RateLimitMiddleware` — in-process sliding window (замена на Redis-лимитер
  или `limit_req` в Nginx для мультипроцессного продакшена отмечена в коде),
  100 запросов/мин по умолчанию, 30/мин для `/api/v1/admin/*`
  (`RATE_LIMIT_PER_MINUTE`, `RATE_LIMIT_ADMIN_PER_MINUTE`,
  `RATE_LIMIT_ENABLED=false` в тестах).
- `STORE_RAW_LISTING_CONTENT` — при `false` `upsert_listing()` не сохраняет
  текст объявления/фото/сырой JSON провайдера, только структурированные поля
  (модель, цена, город и т.д.) — минимизация избыточных данных.
- Секреты — только через `.env`/переменные окружения, не в репозитории.

## API (актуальный список, `/api/v1/*`)

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/v1/user/register`, `/login` | регистрация/вход, возвращают JWT |
| GET/PUT | `/api/v1/user`, `/api/v1/user/settings` | профиль и настройки уведомлений |
| POST | `/api/v1/search` | асинхронный сбор объявлений по фильтрам → `job_id` |
| GET | `/api/v1/search/{job_id}` | статус задания |
| GET | `/api/v1/listings` | список с фильтрами/сортировкой/пагинацией |
| GET | `/api/v1/listings/{id}` | карточка объявления |
| GET | `/api/v1/deal/{id}` | карточка + Price Engine + чек-лист + риски |
| GET/POST/PUT/DELETE | `/api/v1/filters` | сохранённые фильтры пользователя |
| POST/GET/DELETE | `/api/v1/subscribe-notifications` | подписка на уведомления по фильтру |
| POST | `/api/v1/imei-check/request` | двухуровневая IMEI-проверка (очередь) |
| GET | `/api/v1/imei-check/{id}` | результат проверки |
| GET | `/api/v1/billing/status`, POST `/webhook` | статус подписки, приём вебхука |
| GET | `/api/v1/admin/users`, `/stats`, `/listings/export.csv` | админ-панель (роль admin) |
| GET | `/api/v1/stats` | агрегаты цен по модели/городу |
| GET | `/docs`, `/api-docs`, `/openapi.json` | Swagger UI / OpenAPI-схема |

Полная схема — `openapi.yaml` в корне репозитория (регенерируется
`python -m scripts.export_openapi`) и `Postman_collection.json` с примерами
запросов по всем разделам.

## Запуск

```bash
cp .env.example .env
docker compose up --build
# API:      http://localhost:8000/docs  (или /api-docs)
# worker + beat — отдельные сервисы в том же docker-compose.yml
```

Локально без Docker:

```bash
pip install -r requirements-dev.txt
alembic upgrade head
python -m scripts.seed        # демо-админ/пользователь + ~45 объявлений
uvicorn app.main:app --reload
```

Демо-аккаунты после `scripts/seed.py`: `admin@phonescout.dev` / `admin12345`
(роль admin), `demo@phonescout.dev` / `demo12345`.

## Тесты

```bash
pytest --cov=app
```

125+ тестов, включая:

- **Price Engine** (`test_price_engine.py`) — взвешенная медиана, формулы
  Expected Sale/Max Buy Price, ограничение Deal Score критическим риском;
- **IMEI** (`test_imei_engine.py`, `test_imei_provider_contract.py`,
  `test_api_imei.py`) — Luhn-проверка, контрактный тест мок-провайдера
  (детерминированный ответ на фиксированный IMEI), сквозной сценарий очереди
  через API (free tier / эскалация в paid tier / scoping по владельцу);
- **Auth/роли** (`test_api_auth.py`, `test_api_admin.py`) — регистрация,
  дубликат email, неверный пароль, `401` без токена, `403` без роли admin;
- **Текстовый анализ рисков** (`test_text_risk.py`);
- **Rate limiter** (`test_rate_limiter.py`) — юнит-тест лимитера отдельно от
  HTTP-стека (в самих API-тестах лимитер выключен через `RATE_LIMIT_ENABLED=false`);
- **GDPR-флаг** (`test_gdpr_flag.py`) — `STORE_RAW_LISTING_CONTENT=false`
  блокирует сохранение текста/фото;
- **Уведомления** (`test_notifications_task.py`, `test_api_notifications.py`) —
  подписка требует `consent`, рассылка находит только новые объявления;
- **Биллинг** (`test_api_billing.py`) — статус по умолчанию `free`, вебхук
  обновляет план/статус;
- сквозной приёмочный тест
  `test_api_search.py::test_search_job_collects_and_persists_at_least_100_listings`
  — `POST /api/v1/search` с `limit=120` сохраняет все 120 объявлений и они
  видны через `/api/v1/listings` (критерий приёмки ≥100 объявлений за запуск).

## CI/CD

`.github/workflows/ci.yml`: `ruff check` → (`pytest --cov` и проверка
миграций `alembic upgrade head` / `downgrade base` — параллельно) → `docker
build` → на `main` публикация `ghcr.io/<repo>:dev`.

## Известные ограничения / TODO

- **OCR/фото** (`app/services/image_risk.py`) и **ML-анализ текста** —
  явные заглушки за `Protocol`-интерфейсом; реализация подключается без
  изменения вызывающего кода.
- **`ApifyProvider` / `AvitoOfficialProvider`** — документированные
  заглушки (`NotImplementedError`): Apify требует реальный actor run,
  официальный Avito API не имеет публичного поиска чужих объявлений.
- **Биллинг** — `NullBillingProvider` доверяет вебхуку как есть; реальная
  интеграция (Stripe/Paddle/ЮKassa) требует проверки подписи запроса.
- **Rate limiter** — in-process (не переживает рестарт/не шарится между
  репликами); для прод-масштаба — Redis-лимитер или Nginx `limit_req`.
- **Terraform** (`terraform/main.tf`) — только заготовка структуры
  (переменные, провайдер), без реальных ресурсов конкретного облака.
- **Email-уведомления** — только логируются, SMTP/провайдер не подключён.
