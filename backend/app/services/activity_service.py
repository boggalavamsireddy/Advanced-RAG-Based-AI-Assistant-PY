"""Activity logging helper."""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.models import ActivityLog


def log_activity(
    db: Session,
    user_id: str,
    action_type: str,
    description: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
) -> ActivityLog:
    """Create an activity log entry in the current transaction."""
    entry = ActivityLog(
        user_id=user_id,
        action_type=action_type,
        description=description[:300],
        entity_type=entity_type,
        entity_id=entity_id,
    )
    db.add(entry)
    return entry
