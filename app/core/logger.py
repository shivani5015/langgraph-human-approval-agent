import logging
import os
from datetime import datetime

os.makedirs("logs", exist_ok=True)

log_file = f"logs/{datetime.now().strftime('%d_%m_%Y_%H_%M_%S')}.log"

# Configure file logging
logging.basicConfig(
    filename=log_file,
    format="[%(asctime)s] %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
    
)

# library ka shor band - sirf apne project ka log rahe
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpx2").setLevel(logging.WARNING)
logging.getLogger("google_genai").setLevel(logging.WARNING)

def get_logger(name):
    logger = logging.getLogger(name)

    if not logger.handlers:
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter(
            "[%(asctime)s] %(name)s - %(levelname)s - %(message)s"
        ))
        logger.addHandler(console)
    return logger


if __name__ == "__main__":
    log = get_logger("logger")
    log.info("Logger started successfully")