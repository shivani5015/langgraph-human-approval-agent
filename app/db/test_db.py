from app.db.session import engine
from app.core.logger import get_logger

logger = get_logger(__name__)

try:
    connection = engine.connect()
    logger.info("Database connected successfully!")
    connection.close()

except Exception as e:
    logger.error(f"Connection failed: {e}")