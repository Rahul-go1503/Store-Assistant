
import os
import urllib.parse
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from dotenv import load_dotenv

load_dotenv()

def get_engine() -> Engine:
    """Create and return a SQLAlchemy engine for SQL Server."""
    server = os.getenv("SQL_SERVER", "localhost")
    database = os.getenv("SQL_DATABASE")
    username = os.getenv("SQL_USER")
    password = os.getenv("SQL_PASSWORD")

    connection_string = (
        f"mssql+pyodbc://{username}:{password}@{server}/{database}"
        "?driver=ODBC+Driver+17+for+SQL+Server"
    )
    # print(connection_string)
    engine = create_engine(connection_string)
    return engine


def fetch_df(engine: Engine, sql: str, params: dict | None = None):
    import pandas as pd
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def fetch_one(engine: Engine, sql: str, params: dict | None = None):
    with engine.connect() as conn:
        res = conn.execute(text(sql), params or {})
        return res.fetchone()

# get_engine()