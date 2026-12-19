import json

from app.db.models import Event
from app.core.logger import get_logger

logger = get_logger(__name__)


# 1. event save karo (duplicate check ke saath)
def save_event(db, event_id, payload):
    old = db.query(Event).filter(Event.event_id == event_id).first()

    if old:
        logger.info(f"Duplicate event: {event_id}")
        return "Duplicate event - already happen"

    db.add(Event(event_id=event_id, payload=json.dumps(payload)))
    db.commit()

    logger.info(f"Event received: {event_id} | user {payload.get('user_id')}")
    return "Event accepted."


# 2. line me sabse purana event uthao (FIFO)
def get_next_event(db):
    return db.query(Event).filter(
        Event.status == "pending"
    ).order_by(Event.id).first()