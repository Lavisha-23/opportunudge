from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery = Celery("opportunudge", broker=settings.redis_url, backend=settings.redis_url, include=["app.workers.tasks"])
celery.conf.update(
    task_serializer="json", accept_content=["json"], result_serializer="json",
    timezone="UTC", enable_utc=True, broker_connection_retry_on_startup=True,
    beat_schedule={"dispatch-due-reminders-every-minute": {
        "task": "send_due_reminders", "schedule": 60.0,
    }},
)
