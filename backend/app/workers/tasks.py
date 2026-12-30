
from datetime import datetime, timezone, timedelta

from celery.utils.log import get_task_logger
from sqlalchemy.orm import Session

from app.workers.celery_app import celery
from app.db.session import SessionLocal
from app.models.entities import (
    Message,
    Opportunity,
    Chat,
    Reminder,
    UserOpportunity,
)
from app.services.ai_pipeline import OpportunityPipeline
from app.services.notifications import notify

log = get_task_logger(__name__)


@celery.task(
    name="process_message_opportunity",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def process_message_opportunity(message_id: int):
    db: Session = SessionLocal()

    try:
        msg = (
            db.query(Message)
            .filter(Message.id == message_id)
            .with_for_update()
            .first()
        )

        if not msg or msg.processed:
            return

        chat = db.get(Chat, msg.chat_id)

        if not chat:
            msg.processed = True
            db.commit()
            return

        pipeline = OpportunityPipeline()

        # Detect the opportunity independently of student interests.
        result = pipeline.process(msg.content, [])

        if not result:
            msg.processed = True
            db.commit()
            return

        result.pop("detection_confidence", None)

        opportunity = (
            db.query(Opportunity)
            .filter(Opportunity.message_id == msg.id)
            .first()
        )

        is_new_opportunity = opportunity is None

        if is_new_opportunity:
            opportunity = Opportunity(
                message_id=msg.id,
                **result,
            )
            db.add(opportunity)
            db.flush()

        # Calculate personal scores for each student separately.
        for member in chat.members:
            interests = [
                item.interest
                for item in member.interests
                if item.interest and item.interest.strip()
            ]

            relevance, urgency, priority = pipeline.ranker.score(
                opportunity.category,
                opportunity.deadline,
                interests,
            )

            user_opportunity = (
                db.query(UserOpportunity)
                .filter(
                    UserOpportunity.user_id == member.id,
                    UserOpportunity.opportunity_id == opportunity.id,
                )
                .first()
            )

            if user_opportunity is None:
                user_opportunity = UserOpportunity(
                    user_id=member.id,
                    opportunity_id=opportunity.id,
                )
                db.add(user_opportunity)

            user_opportunity.relevance_score = relevance
            user_opportunity.urgency_score = urgency
            user_opportunity.priority_score = priority

            if is_new_opportunity:
                notify(
                    db,
                    member.id,
                    "New opportunity detected",
                    opportunity.title,
                )

        msg.is_opportunity = True
        msg.processed = True

        db.commit()

    except Exception:
        db.rollback()
        log.exception(
            "Opportunity processing failed for message %s",
            message_id,
        )
        raise

    finally:
        db.close()


@celery.task(name="send_due_reminders")
def send_due_reminders():
    db: Session = SessionLocal()

    try:
        now = datetime.now(timezone.utc)

        due_reminders = (
            db.query(Reminder)
            .filter(
                Reminder.completed.is_(False),
                Reminder.next_notify_at.is_not(None),
                Reminder.next_notify_at <= now,
            )
            .with_for_update(skip_locked=True)
            .all()
        )

        sent_count = 0

        for reminder in due_reminders:
            opportunity = db.get(
                Opportunity,
                reminder.opportunity_id,
            )

            if not opportunity:
                log.warning(
                    "Opportunity %s missing for reminder %s",
                    reminder.opportunity_id,
                    reminder.id,
                )
                reminder.next_notify_at = None
                continue

            notify(
                db,
                reminder.user_id,
                "Reminder: task still pending",
                opportunity.title,
            )

            reminder.sent = True
            reminder.last_notified_at = now
            reminder.notification_count = (
                reminder.notification_count or 0
            ) + 1

            reminder.next_notify_at = now + timedelta(
                minutes=max(5, reminder.repeat_minutes or 1440)
            )

            sent_count += 1

        db.commit()
        return sent_count

    except Exception:
        db.rollback()
        log.exception("Reminder dispatch failed")
        raise

    finally:
        db.close()



