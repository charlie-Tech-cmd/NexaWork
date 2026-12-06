from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_organization, get_current_user
from app.db.session import get_db
from app.models.announcement import Announcement
from app.models.conversation import Conversation
from app.models.conversation_member import ConversationMember
from app.models.employee import Employee
from app.models.message import Message
from app.models.organization import Organization
from app.models.user import User
from app.schemas.roadmap import SearchResult


router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.get("", response_model=list[SearchResult])
def global_search(q: str = Query(min_length=2, max_length=200), current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    term = q.strip()
    results: list[SearchResult] = []
    employees = db.scalars(select(Employee).where(Employee.organization_id == org.id, Employee.job_title.ilike(f"%{term}%")).limit(10)).all()
    for employee in employees:
        results.append(SearchResult(type="employee", id=employee.id, title=employee.job_title or "Employee", snippet=f"Employee record {employee.employee_id}"))
    users = db.scalars(select(User).where(User.organization_id == org.id, User.full_name.ilike(f"%{term}%")).limit(10)).all()
    for user in users:
        results.append(SearchResult(type="person", id=user.id, title=user.full_name, snippet=None))
    announcements = db.scalars(select(Announcement).where(Announcement.organization_id == org.id, Announcement.title.ilike(f"%{term}%")).limit(10)).all()
    for announcement in announcements:
        results.append(SearchResult(type="announcement", id=announcement.id, title=announcement.title, snippet=announcement.body[:200]))
    channel_ids = db.scalars(select(ConversationMember.conversation_id).join(
        Conversation,
        Conversation.id == ConversationMember.conversation_id,
    ).where(
        ConversationMember.organization_id == org.id,
        ConversationMember.user_id == current_user.id,
        Conversation.conversation_type == "channel",
    ))
    channels = db.scalars(select(Conversation).where(
        Conversation.organization_id == org.id,
        Conversation.conversation_type == "channel",
        Conversation.name.ilike(f"%{term}%"),
        or_(Conversation.channel_visibility == "public", Conversation.id.in_(channel_ids)),
    ).limit(10)).all()
    for channel in channels:
        results.append(SearchResult(type="channel", id=channel.id, title=channel.name or "Channel", snippet=channel.channel_visibility))
    authorized_conversation_ids = select(ConversationMember.conversation_id).where(
        ConversationMember.organization_id == org.id,
        ConversationMember.user_id == current_user.id,
    )
    messages = db.scalars(select(Message).where(
        Message.organization_id == org.id,
        Message.body.ilike(f"%{term}%"),
        Message.conversation_id.in_(authorized_conversation_ids),
    ).limit(10)).all()
    for message in messages:
        results.append(SearchResult(type="message", id=message.id, title=f"Message {message.id}", snippet=message.body[:200]))
    return results[:50]
