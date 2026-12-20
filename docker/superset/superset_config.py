import os
from sqlalchemy.engine import URL

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

SQLALCHEMY_DATABASE_URI = URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ["SUPERSET_DB_USER"],
    password=os.environ["SUPERSET_DB_PASSWORD"],
    host="postgres",
    port=5432,
    database=os.environ["SUPERSET_DB"],
).render_as_string(hide_password=False)
