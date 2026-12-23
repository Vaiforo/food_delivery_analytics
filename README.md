# В каких районах в обед растёт число заказов и как меняется доля опозданий

Датасет проекта - [данные о доставке еды Meituan](https://github.com/meituan/Meituan-INFORMS-TSL-Research-Challenge/blob/main/all_waybill_info_meituan_0322.csv.zip).

[Условия использования данных](https://github.com/meituan/Meituan-INFORMS-TSL-Research-Challenge/blob/main/License.txt) - CC BY-NC 4.0.

This research was supported by data provided by Meituan.

## Идея решения

Сравним, сколько заказов поступает утром и в обед в каждом районе и как меняется доля опозданий. Отдельно посмотрим, сколько времени проходит от оформления заказа до получения еды курьером и сколько занимает путь до клиента.

В исходном CSV 654 343 попытки назначения курьера на 568 546 заказов. У одного заказа нет подтверждения вручения. Для анализа возьмём 568 545 заказов с подтверждённой доставкой и корректным порядком событий.

Для каждого заказа [скрипт](transform.py) формирует три события - создание заказа, получение еды курьером и вручение клиенту. Всего получилось 1 705 635 событий.

```text
CSV → Python → PostgreSQL (replay_source → order_events) → ClickHouse (raw_events)
raw_events → stg_events → mart_orders → mart_hourly_orders
mart_orders и mart_hourly_orders → Superset
```

## Запуск

Скачаем архив по ссылке выше и распакуем файл `all_waybill_info_meituan_0322.csv` в `data/raw/`. Все команды выполним из корня проекта в PowerShell. Понадобятся uv и Docker Compose.

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Заполним в `.env` пароли и `SUPERSET_SECRET_KEY`. Запустим сервисы и дождёмся их готовности.

```powershell
docker compose up -d --build
docker compose ps
```

### Подготовка данных

При первом запуске создадим таблицы и загрузим историю до 24 октября 2022 года, 00:00 по Шанхаю. [Скрипт загрузки в ClickHouse](load_clickhouse.py) запустим только для пустой таблицы `raw_events`.

```powershell
Get-Content sql/01_replay_source.sql | docker compose exec -T postgres psql -U postgres -d food_delivery -v ON_ERROR_STOP=1
uv run python transform.py
Get-Content sql/02_order_events.sql | docker compose exec -T postgres psql -U postgres -d food_delivery -v ON_ERROR_STOP=1
Get-Content sql/03_raw_events.sql | docker compose exec -T clickhouse sh -c 'clickhouse-client --user $CLICKHOUSE_USER --database $CLICKHOUSE_DB'
uv run python load_clickhouse.py
Get-Content sql/04_replay_state.sql | docker compose exec -T postgres psql -U postgres -d food_delivery -v ON_ERROR_STOP=1
docker compose exec -T -w /opt/airflow/dbt airflow /home/airflow/dbt-venv/bin/dbt build
```

## Airflow

В [Airflow](http://localhost:8080) войдём под пользователем `admin`. Пароль посмотрим внутри контейнера.

```powershell
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

Во вкладке DAGs включим [replay_events](dags/replay_events.py). Каждые 5 минут Airflow публикует следующие 30 минут истории в PostgreSQL и переносит события в ClickHouse. Исходные даты сохраняются.

После сверки событий в `order_events` и `stg_events` Airflow записывает начало следующего интервала в `replay_state`. При повторном запуске одного интервала PostgreSQL пропускает дубли по ключу заказа и типа события, а [stg_events](dbt/models/stg_events.sql) убирает повторы из ClickHouse.

Когда история заканчивается, задачи пропускаются. DAG можно поставить на паузу.

## Superset

При первом запуске создадим пользователя и инициализируем Superset.

```powershell
docker compose exec superset superset db upgrade
docker compose exec superset superset fab create-admin
docker compose exec superset superset init
```

Войдём в [Superset](http://localhost:8088) под созданным пользователем. В разделе **Dashboards** нажмём **Import** и выберем [архив с дашбордами](superset/dashboards.zip). Распаковывать его не нужно. Если Superset запросит пароль для ClickHouse, введём значение `CLICKHOUSE_PASSWORD` из `.env`.

Вместе с дашбордами импортируем подключение к ClickHouse (`clickhouse:8123`, база `analytics`, пользователь `analytics`), датасеты [mart_orders](dbt/models/mart_orders.sql) и [mart_hourly_orders](dbt/models/mart_hourly_orders.sql), графики и фильтры. Данных заказов в архиве нет, их загрузим на этапе подготовки данных.

Откроем оба дашборда и проверим, что графики загружаются. Отберём заказы по району и дате оформления. Время будем хранить в UTC, а дату и час определим по местному времени Шанхая.

### Спрос и нагрузка

Количество заказов, открытые заказы, время последнего события, нагрузка по часам и районам, топ-10 ресторанов.

![Дашборд «Спрос и нагрузка»](imgs/спрос-и-нагрузка-2026-12-23T18-06-38.207Z.jpg)

### Качество доставки

Среднее время доставки, доля опозданий по часу оформления и длительность этапов по районам.

![Дашборд «Качество доставки»](imgs/качество-доставки-2026-12-23T18-06-50.482Z.jpg)

## Результаты

После загрузки всей истории 85 328 из 568 545 заказов доставили с опозданием (15,01 %).

Сравним два периода за 17-23 октября 2022 года — с 09:00 до 11:00 и с 11:00 до 13:00 по времени оформления заказа. В обед заказов стало больше во всех 23 районах. Доля опозданий выросла в 20 районах и снизилась в районах 4, 12 и 16.

1. В районе 4 число заказов выросло с 1 528 до 3 758, а доля опозданий снизилась с 17,80 % до 14,50 %. Утром от оформления до получения еды курьером проходило в среднем 29,08 минуты, в обед - 17,78. Стоит проверить, на что утром уходит больше времени. В этот этап входят и назначение курьера, и ожидание выдачи.
2. В районе 15 число заказов выросло с 923 до 2 240, а доля опозданий - с 8,88 % до 16,43 %. Время до получения еды увеличилось с 19,93 до 21,01 минуты, а путь до клиента - с 12,66 до 14,61. В первую очередь стоит проверить, где курьеры задерживаются в пути в обед.
