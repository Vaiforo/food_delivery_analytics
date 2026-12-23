import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

load_dotenv()

url = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="127.0.0.1",
    port=5433,
    database=os.environ["POSTGRES_DB"],
)

engine = create_engine(url)

if __name__ == "__main__":
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT COUNT(*) FROM replay_source")
        )
        print("Количество событий:", result.scalar_one())
