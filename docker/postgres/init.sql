\getenv airflow_db AIRFLOW_DB
\getenv airflow_user AIRFLOW_DB_USER
\getenv airflow_password AIRFLOW_DB_PASSWORD

\getenv superset_db SUPERSET_DB
\getenv superset_user SUPERSET_DB_USER
\getenv superset_password SUPERSET_DB_PASSWORD

CREATE USER :"airflow_user" WITH PASSWORD :'airflow_password';
CREATE DATABASE :"airflow_db" OWNER :"airflow_user";

CREATE USER :"superset_user" WITH PASSWORD :'superset_password';
CREATE DATABASE :"superset_db" OWNER :"superset_user";