import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME")

    if not all([DB_USER, DB_PASSWORD, DB_NAME]):
        raise RuntimeError(
            "Database configuration is missing. Set DATABASE_URL or DB_USER/DB_PASSWORD/DB_NAME in .env"
        )

    DATABASE_URL = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()

metadata = MetaData()

def create_tables():
    """Create all tables in the database if they do not exist."""
    Base.metadata.create_all(bind=engine, checkfirst=True)

def drop_tables():
    """Drop all tables in the database."""
    Base.metadata.drop_all(bind=engine)

def create_database():
    """Create the database if it does not exist."""
    db_name = os.getenv('DB_NAME')
    if not db_name:
        raise ValueError("Environment variable 'DB_NAME' is not set.")

    # Use a connection URL without the database name
    base_url = f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}"
    with create_engine(base_url, future=True).connect() as connection:
        result = connection.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'"))
        if not result.scalar():
            connection.execute(text(f"CREATE DATABASE {db_name}"))

def drop_database():
    """Drop the database."""
    db_name = os.getenv('DB_NAME')
    if not db_name:
        raise ValueError("Environment variable 'DB_NAME' is not set.")

    # Use a connection URL without the database name
    base_url = f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}"
    with create_engine(base_url, future=True).connect() as connection:
        connection.execute(text(f"DROP DATABASE {db_name}"))

def delete_all_records():
    """Delete all records from all tables."""
    with engine.connect() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
