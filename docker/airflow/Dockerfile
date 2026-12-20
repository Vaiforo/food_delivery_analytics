FROM apache/airflow:3.1.5-python3.12

USER airflow

RUN python -m venv /home/airflow/dbt-venv && \
    /home/airflow/dbt-venv/bin/pip install --no-cache-dir \
    dbt-clickhouse