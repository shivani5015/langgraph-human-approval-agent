import time
import json
import threading

from app.db.session import SessionLocal
from app.graph.banking_graph import graph
from app.services.event_service import get_next_event
from app.core.logger import get_logger

logger = get_logger(__name__)

MAX_TRIES = 2


# event ko graph se chalao
def run_event(event):
    data = json.loads(event.payload)
    data["thread_id"] = "evt-" + event.event_id

    config = {"configurable": {"thread_id": data["thread_id"]}}
    graph.invoke(data, config)


# background me chalta rehta hai
def worker():
    while True:
        db = SessionLocal()
        event = get_next_event(db)

        if event:
            try:
                run_event(event)
                event.status = "done"
                logger.info(f"Event done: {event.event_id}")

            except Exception as e:
                event.tries = event.tries + 1
                event.error = str(e)[:200]

                if event.tries >= MAX_TRIES:
                    event.status = "dead"
                    logger.error(f"Event dead: {event.event_id}")
                else:
                    logger.error(f"Event fail (try {event.tries}): {e}")

            db.commit()

        db.close()
        time.sleep(2)


# worker chalu karo
def start_worker():
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    logger.info("Worker started")