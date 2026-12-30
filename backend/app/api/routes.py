from datetime import datetime, timezone, timedelta
import hashlib

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.db.session import get_db
from app.models.entities import (
    User,
    Chat,
    Message,
    Opportunity,
    UserOpportunity,
    Reminder,
    UserInterest,
    UserPreference,
    Notification,
    ImportedNotification,
    NotificationPreference,
    CalendarAccount,
)
from app.schemas.api import (
    UserCreate,
    UserOut,
    Token,
    ChatCreate,
    MessageCreate,
    MessageOut,
    ReminderCreate,
    InterestUpdate,
    NotificationPreferencesUpdate,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    settings,
)
from app.services.ai_pipeline import OpportunityPipeline
from app.services.notifications import notify
from app.services.calendar import GoogleCalendarService
from app.workers.tasks import process_message_opportunity


router = APIRouter()
sockets: dict[int, set[WebSocket]] = {}


# ---------------- COMMON HELPERS ----------------

def member(chat: Chat, user: User):
    if user not in chat.members:
        raise HTTPException(403, "You are not a member of this chat")


def user_chats(db: Session, user: User):
    return db.scalars(
        select(Chat).where(Chat.members.any(User.id == user.id))
    ).unique().all()


def get_accessible_opportunity(
    op_id: int,
    user: User,
    db: Session,
) -> Opportunity:
    """
    Return an opportunity only if:
    1. It belongs to the current user, OR
    2. It is linked to a chat in which the current user is a member.

    A 404 is returned for inaccessible opportunities so their existence
    is not disclosed to other users.
    """
    op = db.get(Opportunity, op_id)

    if not op:
        raise HTTPException(404, "Opportunity not found")

    if op.user_id is not None:
        if op.user_id != user.id:
            raise HTTPException(404, "Opportunity not found")
        return op

    if op.message_id is None:
        raise HTTPException(404, "Opportunity not found")

    msg = db.get(Message, op.message_id)

    if not msg:
        raise HTTPException(404, "Opportunity not found")

    chat = db.get(Chat, msg.chat_id)

    if not chat or user not in chat.members:
        raise HTTPException(404, "Opportunity not found")

    return op


def get_or_create_notification_preference(
    db: Session,
    user: User,
):
    pref = db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.user_id == user.id
        )
    )

    if pref is None:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)

    return pref


def update_personal_opportunity_scores(
    db: Session,
    opportunity: Opportunity,
    users: list[User],
    pipeline: OpportunityPipeline,
):
    """Create/update one personal score row per user for a shared opportunity."""
    for member_user in users:
        interests = [
            item.interest.strip()
            for item in member_user.interests
            if item.interest and item.interest.strip()
        ]

        relevance, urgency_score, priority = pipeline.ranker.score(
            opportunity.category,
            opportunity.deadline,
            interests,
        )

        state = db.scalar(
            select(UserOpportunity).where(
                UserOpportunity.user_id == member_user.id,
                UserOpportunity.opportunity_id == opportunity.id,
            )
        )

        if state is None:
            state = UserOpportunity(
                user_id=member_user.id,
                opportunity_id=opportunity.id,
            )
            db.add(state)

        state.relevance_score = relevance
        state.urgency_score = urgency_score
        state.priority_score = priority


# ---------------- AUTH ----------------

@router.post("/auth/register", response_model=UserOut)
def register(
    data: UserCreate,
    db: Session = Depends(get_db),
):
    if len(data.password) < 8:
        raise HTTPException(
            400,
            "Password must contain at least 8 characters",
        )

    existing = db.scalar(
        select(User).where(User.email == data.email)
    )

    if existing:
        raise HTTPException(409, "Email already registered")

    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.post("/auth/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == form.username)
    )

    if not user or not verify_password(
        form.password,
        user.password_hash,
    ):
        raise HTTPException(401, "Incorrect email or password")

    return Token(access_token=create_access_token(user.id))


# ---------------- PROFILE ----------------

@router.get("/profile/me", response_model=UserOut)
def me(
    user: User = Depends(get_current_user),
):
    return user


@router.put("/profile/interests")
def update_interests(
    data: InterestUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    preference = db.scalar(
        select(UserPreference).where(
            UserPreference.user_id == user.id
        )
    )

    if preference is None:
        preference = UserPreference(
            user_id=user.id,
            preferred_categories="",
        )
        db.add(preference)

    categories = [
        category.strip()
        for category in data.preferred_categories
        if category.strip()
    ]

    interests = [
        interest.strip()
        for interest in data.interests
        if interest.strip()
    ]

    preference.preferred_categories = ",".join(categories)

    db.query(UserInterest).filter(
        UserInterest.user_id == user.id
    ).delete(synchronize_session=False)

    for interest in interests:
        db.add(
            UserInterest(
                user_id=user.id,
                interest=interest,
                preferred_categories=",".join(categories),
            )
        )

    db.commit()

    return {
        "interests": interests,
        "preferred_categories": categories,
    }


@router.get("/profile/interests")
def get_interests(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(UserInterest).where(
            UserInterest.user_id == user.id
        )
    ).all()

    preference = db.scalar(
        select(UserPreference).where(
            UserPreference.user_id == user.id
        )
    )

    if preference is not None:
        categories = (
            [
                item.strip()
                for item in preference.preferred_categories.split(",")
                if item.strip()
            ]
            if preference.preferred_categories
            else []
        )
    else:
        categories = (
            [
                item.strip()
                for item in rows[0].preferred_categories.split(",")
                if item.strip()
            ]
            if rows and rows[0].preferred_categories
            else ["Internship", "Job", "Hackathon"]
        )

    return {
        "interests": [row.interest for row in rows],
        "preferred_categories": categories,
    }


@router.get("/profile/notification-preferences")
def get_notification_preferences(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pref = get_or_create_notification_preference(db, user)

    return {
        "opportunity_alerts": pref.opportunity_alerts,
        "deadline_reminders": pref.deadline_reminders,
        "daily_digest": pref.daily_digest,
        "quiet_hours_enabled": pref.quiet_hours_enabled,
        "quiet_hours_start": pref.quiet_hours_start,
        "quiet_hours_end": pref.quiet_hours_end,
    }


@router.put("/profile/notification-preferences")
def update_notification_preferences(
    data: NotificationPreferencesUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pref = db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.user_id == user.id
        )
    )

    if pref is None:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)

    pref.opportunity_alerts = data.opportunity_alerts
    pref.deadline_reminders = data.deadline_reminders
    pref.daily_digest = data.daily_digest
    pref.quiet_hours_enabled = data.quiet_hours_enabled
    pref.quiet_hours_start = data.quiet_hours_start
    pref.quiet_hours_end = data.quiet_hours_end

    db.commit()
    db.refresh(pref)

    return {
        "message": "Notification preferences updated",
        "opportunity_alerts": pref.opportunity_alerts,
        "deadline_reminders": pref.deadline_reminders,
        "daily_digest": pref.daily_digest,
        "quiet_hours_enabled": pref.quiet_hours_enabled,
        "quiet_hours_start": pref.quiet_hours_start,
        "quiet_hours_end": pref.quiet_hours_end,
    }


# ---------------- CHATS ----------------

@router.get("/chats")
def chats(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = []

    for chat in user_chats(db, user):
        messages = sorted(
            chat.messages,
            key=lambda message: message.id,
        )

        result.append(
            {
                "id": chat.id,
                "name": chat.name,
                "is_group": chat.is_group,
                "members": [m.id for m in chat.members],
                "last_message": (
                    messages[-1].content if messages else ""
                ),
            }
        )

    return result


@router.post("/chats")
def create_chat(
    data: ChatCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ids = set(data.member_ids + [user.id])

    members = db.scalars(
        select(User).where(User.id.in_(ids))
    ).all()

    if len(members) != len(ids):
        raise HTTPException(
            404,
            "One or more members not found",
        )

    chat = Chat(
        name=data.name,
        is_group=data.is_group,
        created_by=user.id,
        members=members,
    )

    db.add(chat)
    db.commit()
    db.refresh(chat)

    return {
        "id": chat.id,
        "name": chat.name,
    }

# ---------------- CHAT MESSAGES ----------------

@router.get(
    "/chats/{chat_id}/messages",
    response_model=list[MessageOut],
)
def history(
    chat_id: int,
    limit: int = Query(50, ge=1, le=100),
    before: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    chat = db.get(Chat, chat_id)

    if not chat:
        raise HTTPException(404, "Chat not found")

    member(chat, user)

    query = select(Message).where(
        Message.chat_id == chat_id
    )

    if before is not None:
        query = query.where(Message.id < before)

    rows = db.scalars(
        query.order_by(desc(Message.id)).limit(limit)
    ).all()

    return rows[::-1]


@router.post(
    "/chats/{chat_id}/messages",
    response_model=MessageOut,
)
def send_message(
    chat_id: int,
    data: MessageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    chat = db.get(Chat, chat_id)

    if not chat:
        raise HTTPException(404, "Chat not found")

    member(chat, user)

    content = data.content.strip()

    if not content:
        raise HTTPException(400, "Message cannot be empty")

    msg = Message(
        chat_id=chat_id,
        sender_id=user.id,
        content=content,
    )

    db.add(msg)
    db.commit()
    db.refresh(msg)

    process_message_opportunity.delay(msg.id)

    return msg


# ---------------- PERSONALIZED SCORING ----------------

def calculate_user_scores(
    db: Session,
    opportunity: Opportunity,
    user: User,
    pipeline: OpportunityPipeline,
):
    interests = [
        item.interest.strip()
        for item in user.interests
        if item.interest and item.interest.strip()
    ]

    relevance, urgency_score, priority = pipeline.ranker.score(
        opportunity.category,
        opportunity.deadline,
        interests,
    )

    state = db.scalar(
        select(UserOpportunity).where(
            UserOpportunity.user_id == user.id,
            UserOpportunity.opportunity_id == opportunity.id,
        )
    )

    if state is None:
        state = UserOpportunity(
            user_id=user.id,
            opportunity_id=opportunity.id,
        )
        db.add(state)

    state.relevance_score = relevance
    state.urgency_score = urgency_score
    state.priority_score = priority

    return state


def update_all_member_scores(
    db: Session,
    opportunity: Opportunity,
    chat: Chat,
    pipeline: OpportunityPipeline,
):
    for chat_member in chat.members:
        calculate_user_scores(
            db,
            opportunity,
            chat_member,
            pipeline,
        )


# ---------------- MARK MESSAGE AS OPPORTUNITY ----------------

@router.post("/messages/{message_id}/mark-opportunity")
def mark_opportunity(
    message_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    msg = db.get(Message, message_id)

    if not msg:
        raise HTTPException(404, "Message not found")

    chat = db.get(Chat, msg.chat_id)

    if not chat:
        raise HTTPException(404, "Chat not found")

    member(chat, user)

    pipeline = OpportunityPipeline()

    existing = db.scalar(
        select(Opportunity).where(
            Opportunity.message_id == msg.id
        )
    )

    if existing:
        update_all_member_scores(
            db,
            existing,
            chat,
            pipeline,
        )

        db.commit()

        return {
            "id": existing.id,
            "title": existing.title,
            "already_exists": True,
        }

    result = pipeline.process(msg.content, [])

    if not result:
        result = {
            "title": msg.content[:200],
            "description": msg.content,
            "category": "Other",
            "deadline": None,
            "application_link": None,
            "organizer": None,
            "location": None,
            "eligibility": None,
            "relevance_score": 0.5,
            "urgency_score": 0.5,
            "priority_score": 0.5,
        }

    result.pop("detection_confidence", None)

    msg.is_opportunity = True
    msg.processed = True

    opportunity = Opportunity(
        message_id=msg.id,
        user_id=None,
        **result,
    )

    db.add(opportunity)
    db.flush()

    # Each chat member receives their own scores.
    update_all_member_scores(
        db,
        opportunity,
        chat,
        pipeline,
    )

    for chat_member in chat.members:
        notify(
            db,
            chat_member.id,
            "New opportunity detected",
            opportunity.title,
        )

    db.commit()
    db.refresh(opportunity)

    return {
        "id": opportunity.id,
        "title": opportunity.title,
        "already_exists": False,
    }


# ---------------- OPPORTUNITIES ----------------

@router.get("/opportunities")
def opportunities(
    category: str | None = None,
    urgency: str | None = None,
    saved: bool | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = (
        select(Opportunity, UserOpportunity)
        .join(
            Message,
            Opportunity.message_id == Message.id,
            isouter=True,
        )
        .join(
            Chat,
            Message.chat_id == Chat.id,
            isouter=True,
        )
        .outerjoin(
            UserOpportunity,
            (
                UserOpportunity.opportunity_id == Opportunity.id
            )
            & (
                UserOpportunity.user_id == user.id
            ),
        )
        .where(
            (Opportunity.user_id == user.id)
            |
            (
                Opportunity.user_id.is_(None)
                & Chat.members.any(User.id == user.id)
            )
        )
    )

    if category:
        query = query.where(
            Opportunity.category == category
        )

    rows = db.execute(query).all()

    result = []

    for op, state in rows:

        if state and state.ignored:
            continue

        is_saved = bool(state and state.saved)

        if saved is not None and is_saved != saved:
            continue

        # Personal scores take priority over shared scores.
        relevance = (
            state.relevance_score
            if state is not None
            else op.relevance_score
        )

        urgency_score = (
            state.urgency_score
            if state is not None
            else op.urgency_score
        )

        priority = (
            state.priority_score
            if state is not None
            else op.priority_score
        )

        if urgency == "high" and urgency_score < 0.7:
            continue

        if urgency == "medium" and not (
            0.4 <= urgency_score < 0.7
        ):
            continue

        if urgency == "low" and urgency_score >= 0.4:
            continue

        result.append(
            {
                "id": op.id,
                "title": op.title,
                "description": op.description,
                "category": op.category,
                "deadline": op.deadline,
                "application_link": op.application_link,
                "organizer": op.organizer,
                "location": op.location,
                "urgency_score": urgency_score,
                "relevance_score": relevance,
                "priority_score": priority,
                "saved": is_saved,
            }
        )

    result.sort(
        key=lambda item: item["priority_score"],
        reverse=True,
    )

    return result


# ---------------- OPPORTUNITY DETAILS ----------------

@router.get("/opportunities/{op_id}")
def opportunity_detail(
    op_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    op = get_accessible_opportunity(op_id, user, db)

    state = db.scalar(
        select(UserOpportunity).where(
            UserOpportunity.user_id == user.id,
            UserOpportunity.opportunity_id == op.id,
        )
    )

    return {
        "id": op.id,
        "title": op.title,
        "description": op.description,
        "category": op.category,
        "deadline": op.deadline,
        "application_link": op.application_link,
        "organizer": op.organizer,
        "location": op.location,
        "eligibility": op.eligibility,
        "urgency_score": (
            state.urgency_score if state else op.urgency_score
        ),
        "relevance_score": (
            state.relevance_score if state else op.relevance_score
        ),
        "priority_score": (
            state.priority_score if state else op.priority_score
        ),
        "saved": bool(state and state.saved),
        "ignored": bool(state and state.ignored),
    }


# ---------------- SAVE / IGNORE HELPERS ----------------

def set_state(
    op_id: int,
    user: User,
    db: Session,
    saved: bool | None = None,
    ignored: bool | None = None,
):
    op = get_accessible_opportunity(op_id, user, db)

    state = db.scalar(
        select(UserOpportunity).where(
            UserOpportunity.user_id == user.id,
            UserOpportunity.opportunity_id == op_id,
        )
    )

    if state is None:
        pipeline = OpportunityPipeline()

        state = calculate_user_scores(
            db,
            op,
            user,
            pipeline,
        )

    if saved is not None:
        state.saved = saved

    if ignored is not None:
        state.ignored = ignored

    db.commit()
    db.refresh(state)

    return {
        "saved": state.saved,
        "ignored": state.ignored,
        "relevance_score": state.relevance_score,
        "urgency_score": state.urgency_score,
        "priority_score": state.priority_score,
    }


@router.post("/opportunities/{op_id}/save")
def save(
    op_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return set_state(
        op_id,
        user,
        db,
        saved=True,
    )


@router.post("/opportunities/{op_id}/ignore")
def ignore(
    op_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return set_state(
        op_id,
        user,
        db,
        ignored=True,
    )


@router.delete("/opportunities/{op_id}/save")
def unsave(
    op_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return set_state(
        op_id,
        user,
        db,
        saved=False,
    )


@router.delete("/opportunities/{op_id}/ignore")
def unignore(
    op_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return set_state(
        op_id,
        user,
        db,
        ignored=False,
    )


# ---------------- REMINDERS ----------------

@router.post("/opportunities/{op_id}/reminders")
def reminder(
    op_id: int,
    data: ReminderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    get_accessible_opportunity(op_id, user, db)

    remind_at = data.remind_at

    if remind_at.tzinfo is None:
        raise HTTPException(
            400,
            "remind_at must include a timezone, e.g. +05:30 or Z",
        )

    remind_at = remind_at.astimezone(timezone.utc)

    if remind_at <= datetime.now(timezone.utc):
        raise HTTPException(
            400,
            "remind_at must be in the future",
        )

    if data.repeat_minutes < 5:
        raise HTTPException(
            400,
            "repeat_minutes must be at least 5",
        )

    r = Reminder(
        user_id=user.id,
        opportunity_id=op_id,
        remind_at=remind_at,
        repeat_minutes=data.repeat_minutes,
        next_notify_at=remind_at,
    )

    db.add(r)
    db.commit()
    db.refresh(r)

    return {
        "id": r.id,
        "remind_at": r.remind_at,
        "repeat_minutes": r.repeat_minutes,
        "completed": r.completed,
    }


@router.get("/reminders")
def list_reminders(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(Reminder)
        .where(Reminder.user_id == user.id)
        .order_by(Reminder.remind_at)
    ).all()

    return [
        {
            "id": r.id,
            "opportunity_id": r.opportunity_id,
            "remind_at": r.remind_at,
            "sent": r.sent,
            "completed": r.completed,
            "repeat_minutes": r.repeat_minutes,
            "next_notify_at": r.next_notify_at,
            "notification_count": r.notification_count,
        }
        for r in rows
    ]


@router.delete("/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = db.get(Reminder, reminder_id)

    if not row or row.user_id != user.id:
        raise HTTPException(404, "Reminder not found")

    db.delete(row)
    db.commit()

    return {"deleted": True}


@router.post("/reminders/{reminder_id}/complete")
def complete_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = db.get(Reminder, reminder_id)

    if not row or row.user_id != user.id:
        raise HTTPException(404, "Reminder not found")

    row.completed = True
    row.sent = True
    row.next_notify_at = None

    db.commit()

    return {
        "id": row.id,
        "completed": True,
        "notifications_stopped": True,
    }


@router.post("/reminders/{reminder_id}/snooze")
def snooze_reminder(
    reminder_id: int,
    minutes: int = Query(60, ge=5, le=10080),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = db.get(Reminder, reminder_id)

    if not row or row.user_id != user.id:
        raise HTTPException(404, "Reminder not found")

    if row.completed:
        raise HTTPException(
            409,
            "Reminder is already completed",
        )

    next_time = (
        datetime.now(timezone.utc)
        + timedelta(minutes=minutes)
    )

    row.next_notify_at = next_time

    db.commit()

    return {
        "id": row.id,
        "next_notify_at": row.next_notify_at,
    }
# ---------------- CALENDAR EVENTS ----------------

@router.get("/calendar/events")
def calendar_events(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    saved_ids = select(
        UserOpportunity.opportunity_id
    ).where(
        UserOpportunity.user_id == user.id,
        UserOpportunity.saved.is_(True),
    )

    rows = db.scalars(
        select(Opportunity).where(
            Opportunity.id.in_(saved_ids),
            Opportunity.deadline.is_not(None),
        )
    ).all()

    return [
        {
            "id": op.id,
            "title": op.title,
            "deadline": op.deadline,
            "application_link": op.application_link,
        }
        for op in rows
    ]


# ---------------- NOTIFICATIONS ----------------

@router.get("/notifications")
def notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(desc(Notification.created_at))
    ).all()

    return [
        {
            "id": n.id,
            "title": n.title,
            "body": n.body,
            "read": n.read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = db.get(Notification, notification_id)

    if not row or row.user_id != user.id:
        raise HTTPException(
            404,
            "Notification not found",
        )

    row.read = True
    db.commit()

    return {
        "id": row.id,
        "read": True,
    }


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.read.is_(False),
    ).update(
        {"read": True},
        synchronize_session=False,
    )

    db.commit()

    return {"updated": True}


# ---------------- GOOGLE CALENDAR ----------------

@router.get("/calendar/connect")
def calendar_connect(
    user: User = Depends(get_current_user),
):
    service = GoogleCalendarService()

    state = jwt.encode(
        {
            "sub": str(user.id),
            "purpose": "google_calendar",
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=10),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    try:
        return {
            "authorization_url": service.authorization_url(state)
        }
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))


@router.get("/calendar/callback")
async def calendar_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db),
):
    try:
        claims = jwt.decode(
            state,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )

        if claims.get("purpose") != "google_calendar":
            raise ValueError("Invalid state")

        user_id = int(claims["sub"])

    except (JWTError, ValueError, KeyError):
        raise HTTPException(
            400,
            "Invalid or expired Google OAuth state",
        )

    if not db.get(User, user_id):
        raise HTTPException(404, "User not found")

    service = GoogleCalendarService()

    try:
        token_data = await service.exchange_code(code)
        service.store_account(db, user_id, token_data)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

    return {
        "connected": True,
        "message": (
            "Google Calendar connected successfully. "
            "You can close this page."
        ),
    }


@router.get("/calendar/status")
def calendar_status(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    account = db.scalar(
        select(CalendarAccount).where(
            CalendarAccount.user_id == user.id
        )
    )

    return {"connected": account is not None}


@router.post("/calendar/events/{opportunity_id}")
async def sync_calendar_event(
    opportunity_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    op = get_accessible_opportunity(
        opportunity_id,
        user,
        db,
    )

    if not op.deadline:
        raise HTTPException(
            400,
            "This opportunity has no deadline",
        )

    account = db.scalar(
        select(CalendarAccount).where(
            CalendarAccount.user_id == user.id
        )
    )

    if not account:
        raise HTTPException(
            409,
            "Connect Google Calendar first",
        )

    result = await GoogleCalendarService().create_deadline_event(
        account,
        op.title,
        op.deadline,
        op.description,
    )

    return {
        "created": True,
        "event_id": result.get("id"),
        "html_link": result.get("htmlLink"),
    }


# ---------------- ANDROID WHATSAPP NOTIFICATION INGESTION ----------------

class AndroidNotificationIn(BaseModel):
    package_name: str = Field(
        min_length=3,
        max_length=180,
    )
    title: str = Field(
        default="",
        max_length=300,
    )
    text: str = Field(
        min_length=1,
        max_length=12000,
    )
    posted_at: datetime | None = None


@router.post("/integrations/android/notifications")
def ingest_android_notification(
    data: AndroidNotificationIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    allowed_packages = {
        "com.whatsapp",
        "com.whatsapp.w4b",
    }

    if data.package_name not in allowed_packages:
        raise HTTPException(
            400,
            "Only WhatsApp notifications are accepted",
        )

    title = data.title.strip()
    text = data.text.strip()

    content = "\n".join(
        part for part in [title, text] if part
    )

    if not content:
        raise HTTPException(
            400,
            "Notification content cannot be empty",
        )

    received_at = data.posted_at or datetime.now(timezone.utc)

    if received_at.tzinfo is None:
        received_at = received_at.replace(
            tzinfo=timezone.utc
        )
    else:
        received_at = received_at.astimezone(timezone.utc)

    digest = hashlib.sha256(
        (
            f"{user.id}|{data.package_name}|"
            f"{content}"
        ).encode("utf-8")
    ).hexdigest()

    duplicate = db.scalar(
        select(ImportedNotification).where(
            ImportedNotification.content_hash == digest
        )
    )

    if duplicate:
        return {
            "accepted": True,
            "duplicate": True,
            "opportunity_created": False,
        }

    interests = [
        item.interest
        for item in db.scalars(
            select(UserInterest).where(
                UserInterest.user_id == user.id
            )
        ).all()
    ]

    result = OpportunityPipeline().process(
        content,
        interests,
    )

    # Privacy: messages that are not opportunities are never stored.
    if not result:
        return {
            "accepted": True,
            "duplicate": False,
            "opportunity_created": False,
        }

    imported = ImportedNotification(
        user_id=user.id,
        source_package=data.package_name,
        source_title=title,
        content=text,
        content_hash=digest,
        received_at=received_at,
    )

    db.add(imported)
    db.flush()

    created = False

    if result:
        result.pop("detection_confidence", None)

        op = Opportunity(
            user_id=user.id,
            message_id=None,
            **result,
        )

        db.add(op)
        db.flush()

        notify(
            db,
            user.id,
            "New opportunity detected",
            op.title,
        )

        created = True

    imported.processed = True

    db.commit()

    return {
        "accepted": True,
        "duplicate": False,
        "opportunity_created": created,
    }
