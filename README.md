# AvitoPhones — backend API и архитектура

Бэкенд для сервиса перекупов: собирает объявления о телефонах, оценивает их
по чек-листу качества и считает потенциальную прибыль относительно рыночной
цены. Соответствует ТЗ из `docs`-промта «Code»: REST API, асинхронный
пайплайн сбора данных с дедупликацией, юнит-тесты ключевой логики, CI/CD.

## Стек

- **API**: FastAPI + Pydantic v2, sync SQLAlchemy 2.0
- **БД**: PostgreSQL (продакшн) / SQLite (тесты — та же кодовая база, без docker)
- **Миграции**: Alembic
- **Очередь задач**: Celery + Redis (брокер и result backend)
- **Тесты**: pytest, `task_always_eager` для Celery — пайплайн проверяется без брокера
- **CI/CD**: GitHub Actions — lint → test → build → deploy (dev, GHCR)

## Архитектура

```mermaid
flowchart LR
    Client[Клиент / фронтенд] -->|REST| API[FastAPI]
    API -->|job_id| Client
    API --> DB[(PostgreSQL)]
    API -->|.delay| Broker[(Redis)]
    Beat[Celery beat: раз в N сек] -->|dispatch_active_filters| Broker
    Broker --> Worker[Celery worker]
    Worker -->|run_collection_job| Provider[Provider: Mock / RestApp / Apify]
    Provider --> Worker
    Worker -->|upsert по avito_id| DB
    Worker -->|check_listing.delay на каждое объявление| Broker
    Broker --> Worker
    Worker -->|OCR/IMEI/iCloud + score + profit| DB
    Client -->|GET /api/listings| API
```

Ключевое архитектурное решение: **источник данных абстрагирован интерфейсом
`ListingProvider`** (`app/collectors/base.py`). Реальный скрейпинг avito.ru
нарушает Условия использования и robots.txt, поэтому:

- `MockProvider` — детерминированный генератор объявлений для dev/CI/демо
  (используется по умолчанию, `LISTING_PROVIDER=mock`). Позволяет
  прогонять весь пайплайн (сбор → дедуп → проверки → скоринг) без внешних
  зависимостей и без юридических рисков.
- `RestAppProvider` — рабочий скелет интеграции с легальным платным
  провайдером (rest-app.net / Apify Avito actor). Переключается через
  `LISTING_PROVIDER=restapp` + `RESTAPP_API_KEY`. Парсер ответа
  (`parse_restapp_response`) покрыт юнит-тестами.

## Модель данных (ER)

```mermaid
erDiagram
    Sellers ||--o{ Listings : posts
    Listings ||--o{ PriceHistory : tracks
    Listings ||--o| ListingChecks : evaluated_by
    SavedFilters ||--o{ Alerts : triggers
    CollectionJobs {
        string id PK
        string user_id
        json params
        string status
        int result_count
    }
```

- **Listings** — объявление; `avito_id` уникален, это ключ дедупликации.
- **PriceHistory** — запись добавляется при первом сохранении объявления и
  при каждом изменении цены.
- **ListingChecks** — результат асинхронных проверок (OCR/IMEI/iCloud) +
  расчётный `score`/`market_price_estimate`/`max_buy_price`/`expected_profit`.
- **SavedFilters / Alerts** — сохранённые поисковые запросы пользователя и
  подписки на новые объявления по ним (используются `Celery beat`'ом).
- **CollectionJobs** — асинхронные задания, создаваемые `POST /api/search`.

Миграция: `alembic/versions/0001_initial.py`.

## Пайплайн сбора данных

1. `Celery beat` каждые `COLLECTION_INTERVAL_SECONDS` (по умолчанию 60)
   запускает `dispatch_active_filters` — превращает каждый активный
   `SavedFilter` в `CollectionJob` и ставит `run_collection_job` в очередь.
   `POST /api/search` делает то же самое по запросу пользователя.
2. `run_collection_job(job_id)`:
   - помечает job `running`;
   - вызывает `provider.search(params)` — получает список «сырых»
     объявлений;
   - для каждого — `upsert_listing()`: **дедупликация по `avito_id`**
     (найти-или-создать), обновление изменившихся полей, запись в
     `PriceHistory` при изменении цены;
   - на каждое объявление ставит `check_listing.delay(listing_id)`;
   - помечает job `completed`/`failed` с диагностикой в `error`.
3. `check_listing(listing_id)` → `evaluate_listing()`:
   - OCR по фото (стаб — интерфейс готов, реализация Tesseract подключается
     отдельно) → извлечение IMEI из текста/OCR → проверка формата;
   - эвристика статуса iCloud по ключевым словам в тексте/OCR;
   - `estimate_market_price()` — медиана цен сравнимых активных объявлений
     (та же модель+память+город за `MARKET_LOOKBACK_DAYS` дней, с
     постепенным расширением выборки при нехватке данных, `None` если
     сравнивать не с чем);
   - `calculate_profit()` — по формулам ниже;
   - `score_listing()` — 11-пунктовый чек-лист (+1/0/-1 за критерий,
     критический дефект — iCloud-блокировка, «после воды» и т.п. —
     обнуляет итог сверху);
   - результат сохраняется в `ListingChecks`.

Все стадии не падают при отсутствии данных: неизвестный признак — `None`,
рыночная цена без сравнимых объявлений — `None` → прибыль тоже `None`, а
не ошибка.

## Формулы

```
max_buy_price   = market_price − desired_profit − expenses
expected_profit = market_price − listing_price − expenses
```

`market_price` — медиана цен сравнимых активных объявлений;
`expenses` — `DEFAULT_EXPECTED_COSTS` (настраиваемая константа, ₽);
`desired_profit` — 0 по умолчанию (используется при построении `max_buy_price`
как верхней границы закупочной цены).

Скоринг — сумма баллов по 11 критериям (цена ниже рынка, популярность
модели, состояние корпуса, экран, батарея, Face ID, камера, сеть, IMEI,
отсутствие iCloud-блока, адекватность продавца), каждый `+1/0/-1`;
критический дефект (iCloud-блок, «после воды», «не включается») ограничивает
итог сверху нулём независимо от суммы.

## API

Аутентификация — заглушка: заголовок `X-User-Id` (в проде заменяется на
JWT/сессии); без заголовка все пользователи делят анонимного пользователя.

### `POST /api/search`
Запускает асинхронный сбор по фильтрам. Тело — `SearchRequest`
(`city`, `model`, `storage_gb`, `price_min`, `price_max`, `condition`,
`keywords`, `date_from`, `date_to`, `limit`). Возвращает `202` с
`{job_id, status}`.

### `GET /api/search/{job_id}`
Статус задания: `pending` → `running` → `completed`/`failed`,
`result_count`, `error`. `404`, если job не найден.

### `GET /api/listings`
Параметры: `city`, `model`, `storage_gb`, `price_min`, `price_max`,
`date_from`, `date_to`, `min_score`, `min_profit`, `sort`
(`price|-price|date|-date|score|-score|profit|-profit`), `page`,
`page_size`. Возвращает `{items, total, page, page_size}`.

### `GET /api/listings/{id}`
Полная карточка объявления: атрибуты, продавец, история цены (через
связь), вложенный объект `check` (проверки + `market_analysis`).
`404`, если не найдено.

### `GET /api/filters`, `POST /api/filters`, `GET/PUT/DELETE /api/filters/{id}`
CRUD сохранённых фильтров пользователя (`name` + `params: SearchRequest`).

### `POST /api/alerts`
Подписка на оповещения о новых объявлениях по сохранённому фильтру
(`filter_id`, `channel: email|telegram`, `destination`). Также
`GET /api/alerts` и `DELETE /api/alerts/{id}`.

### `GET /api/stats`
Агрегаты по модели/городу: `count`, `avg_price`, `median_price`,
`min_price`, `max_price`. Пустой набор данных → `{"items": []}`, не ошибка.

## Запуск

```bash
cp .env.example .env
docker compose up --build
# API:    http://localhost:8000/docs
# worker + beat поднимаются отдельными сервисами в том же compose-файле
```

Локально без Docker:

```bash
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

## Тесты

```bash
pytest --cov=app
```

Тесты используют файловый SQLite (см. `conftest.py`) и
`CELERY_TASK_ALWAYS_EAGER=true`, поэтому весь пайплайн — от `POST /api/search`
до сохранённых `Listings`/`ListingChecks` — прогоняется синхронно, без
поднятия Postgres/Redis. Покрытие:

- `test_scoring.py`, `test_profit.py`, `test_market.py` — формулы и
  граничные случаи (нет рыночных данных, критический дефект и т.д.);
- `test_dedup.py` — дедупликация по `avito_id`, история цен;
- `test_icloud_heuristic.py`, `test_imei.py` — эвристики проверок;
- `test_restapp_parser.py` — парсинг ответа стороннего провайдера
  (в т.ч. неполные/битые записи);
- `test_evaluation.py` — сквозной расчёт score/profit на реальных данных
  в БД;
- `test_api_*.py` — эндпойнты: валидация, 404 на отсутствующие данные,
  пагинация/фильтры/сортировка, CRUD фильтров и алертов;
- `test_api_search.py::test_search_job_collects_and_persists_at_least_100_listings` —
  прогоняет `POST /api/search` с `limit=120` и проверяет, что все 120
  объявлений сохранены и видны через `/api/listings` (критерий приёмки:
  ≥100 объявлений за запуск), плюс отдельный тест на дедупликацию при
  повторном запуске того же поиска.

## CI/CD

`.github/workflows/ci.yml`: `ruff check` → `pytest --cov` → `docker build`
→ (на `main`) публикация образа в `ghcr.io/<repo>:dev`. Реальный деплой в
конкретную dev-инфраструктуру (k8s/VM) подключается отдельным шагом,
который забирает этот тег.

## Известные ограничения / TODO

- OCR (`app/checks/ocr.py`) и проверка IMEI во внешнем реестре
  (`app/checks/imei.py::verify_imei`) — стабы с явным контрактом
  (`None` = «не проверено»); интеграция с Tesseract/внешним API
  подключается без изменения вызывающего кода.
- `RestAppProvider` не покрыт live-тестами (требует платного ключа) —
  покрыт юнит-тестом парсера ответа.
- Реальный скрейпинг avito.ru намеренно не реализован — противоречит
  Условиям использования и robots.txt сайта; см. `RestAppProvider`.
