from datetime import date, timedelta
from app.core.database import SessionLocal
from app.models.document import Document
from app.models.user import User
from app.services.telegram_bot import send_telegram_message
import asyncio

REMINDER_DAYS = [15, 7, 1]

def check_and_send_reminders():
    db = SessionLocal()
    try:
        today = date.today()
        for days in REMINDER_DAYS:
            target_date = today + timedelta(days=days)
            docs = db.query(Document).filter(
                Document.expiry_date == target_date
            ).all()
            for doc in docs:
                user = db.query(User).filter(User.id == doc.created_by).first()
                if user and user.telegram_chat_id:
                    msg = (
                        f"⚠️ *Document Expiry Reminder*\n\n"
                        f"📄 *{doc.name}*\n"
                        f"📅 Expires in *{days} day(s)* on {doc.expiry_date}\n"
                    )
                    asyncio.run(send_telegram_message(user.telegram_chat_id, msg))
    finally:
        db.close()
