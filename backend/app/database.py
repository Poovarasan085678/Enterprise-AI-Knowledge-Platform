from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.logger import logger

# ── Engine ──────────────────────────────────────────────────
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,      # test connection before using
    pool_size=10,            # number of persistent connections
    max_overflow=20,         # extra connections when pool is full
    pool_recycle=3600,       # recycle connections every hour
    echo=False,              # set True to log all SQL queries
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency injection for database sessions.
    Yields a session and closes it when done.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """
    Create all tables defined in models.
    Import all models here so SQLAlchemy knows about them.
    """
    logger.info("Creating database tables...")

    # Import all models so they register with Base
    from app.models.user import User
    from app.models.document import Document
    from app.models.chunk import Chunk
    from app.models.embedding import Embedding
    from app.models.chat import ChatSession, ChatMessage
    from app.models.evaluation import Evaluation

    Base.metadata.create_all(bind=engine)
    logger.info("Tables created successfully")


def check_db_connection() -> bool:
    """Check if database is reachable."""
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False