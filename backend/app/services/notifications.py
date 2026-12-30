
from sqlalchemy.orm import Session

from app.models.entities import Notification


def notify(
    db: Session,
    user_id: int,
    title: str,
    body: str,
) -> Notification:
    item = Notification(
        user_id=user_id,
        title=title,
        body=body,
    )

    db.add(item)
    db.flush()

    return item
