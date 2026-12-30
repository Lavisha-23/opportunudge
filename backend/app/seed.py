from app.db.session import Base,engine,SessionLocal
from app.models.entities import User,Chat,Message,UserInterest
from app.core.security import hash_password
from app.workers.tasks import process_message_opportunity
Base.metadata.create_all(bind=engine); db=SessionLocal()
try:
    demo=db.query(User).filter_by(email="student@example.com").first()
    if not demo:
        demo=User(email="student@example.com",full_name="Aarav Student",password_hash=hash_password("student123")); db.add(demo); db.flush()
        db.add_all([UserInterest(user_id=demo.id,interest="AI"),UserInterest(user_id=demo.id,interest="Web Dev")])
        chat=Chat(name="Campus Opportunities",is_group=True,created_by=demo.id,members=[demo]); db.add(chat); db.flush()
        msg=Message(chat_id=chat.id,sender_id=demo.id,content="AI Hackathon 2027: Register now at https://example.com/hackathon. Applications close 25/12/2026. Organized by Campus Innovation Cell."); db.add(msg); db.commit()
        try: process_message_opportunity.delay(msg.id)
        except Exception: pass
    print("Seed complete. Login: student@example.com / student123")
finally: db.close()
