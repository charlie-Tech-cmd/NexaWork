from sqlalchemy import create_engine

from app.core.config import settings


database_url = settings.database_url

engine = create_engine(
    database_url,
    pool_pre_ping=True,
)