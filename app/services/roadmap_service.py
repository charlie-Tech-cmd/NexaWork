from datetime import datetime, timezone
from secrets import token_urlsafe

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai import AIConversation, AIMessage, AIKnowledgeSource
from app.models.meeting import Meeting, MeetingParticipant
from app.models.notification import Notification
from app.models.user import User


def create_meeting(db: Session, organization_id: int, host_user_id: int, payload) -> Meeting:
    if payload.ends_at is not None and payload.ends_at <= payload.starts_at:
        raise ValueError("Meeting end time must be after the start time")
    meeting = Meeting(
        organization_id=organization_id,
        host_user_id=host_user_id,
        title=payload.title,
        description=payload.description,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        status="scheduled",
        meeting_link=f"/meetings/{token_urlsafe(18)}",
    )
    db.add(meeting)
    db.flush()
    db.add(MeetingParticipant(meeting_id=meeting.id, organization_id=organization_id, user_id=host_user_id, role="host"))
    seen = {host_user_id}
    for user_id in payload.participant_user_ids:
        if user_id in seen:
            continue
        user = db.scalar(select(User).where(User.id == user_id, User.organization_id == organization_id, User.is_active.is_(True)))
        if user is None:
            raise ValueError("Every participant must be an active member of the organization")
        seen.add(user_id)
        db.add(MeetingParticipant(meeting_id=meeting.id, organization_id=organization_id, user_id=user_id, role="participant"))
    db.commit()
    db.refresh(meeting)
    return meeting


def transition_meeting(db: Session, organization_id: int, meeting_id: int, actor_id: int, status: str) -> Meeting:
    meeting = db.scalar(select(Meeting).where(Meeting.id == meeting_id, Meeting.organization_id == organization_id))
    if meeting is None:
        raise LookupError("Meeting not found")
    if meeting.host_user_id != actor_id:
        raise PermissionError("Only the meeting host can change its state")
    if status not in {"active", "completed", "cancelled"}:
        raise ValueError("Invalid meeting state")
    meeting.status = status
    if status in {"completed", "cancelled"}:
        meeting.ends_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(meeting)
    return meeting


def remove_meeting_participant(db: Session, organization_id: int, meeting_id: int, actor_id: int, participant_id: int, blocked: bool) -> None:
    meeting = db.scalar(select(Meeting).where(Meeting.id == meeting_id, Meeting.organization_id == organization_id))
    if meeting is None:
        raise LookupError("Meeting not found")
    if meeting.host_user_id != actor_id:
        raise PermissionError("Only the meeting host can remove participants")
    participant = db.scalar(select(MeetingParticipant).where(
        MeetingParticipant.meeting_id == meeting_id,
        MeetingParticipant.organization_id == organization_id,
        MeetingParticipant.user_id == participant_id,
    ))
    if participant is None:
        raise LookupError("Participant not found")
    participant.removed_at = datetime.now(timezone.utc)
    participant.blocked_rejoin = blocked
    db.commit()


class AIProvider:
    def answer(self, *, question: str, sources: list[str]) -> str:
        if not sources:
            return "I do not have permission-approved workspace knowledge for that question."
        matches = [source for source in sources if any(word.lower() in source.lower() for word in question.split())]
        if not matches:
            return "I could not find a permission-approved workspace policy matching that request."
        return "Approved workspace information: " + " ".join(matches[:3])


def create_ai_conversation(db: Session, organization_id: int, user_id: int, title: str) -> AIConversation:
    conversation = AIConversation(organization_id=organization_id, user_id=user_id, title=title)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def ask_ai(db: Session, organization_id: int, user_id: int, conversation_id: int, content: str) -> list[AIMessage]:
    conversation = db.scalar(select(AIConversation).where(
        AIConversation.id == conversation_id,
        AIConversation.organization_id == organization_id,
        AIConversation.user_id == user_id,
    ))
    if conversation is None:
        raise LookupError("AI conversation not found")
    db.add(AIMessage(conversation_id=conversation.id, role="user", content=content))
    sources = db.scalars(select(AIKnowledgeSource.content).where(
        AIKnowledgeSource.organization_id == organization_id,
        AIKnowledgeSource.is_active.is_(True),
    ).limit(50)).all()
    answer = AIProvider().answer(question=content, sources=list(sources))
    db.add(AIMessage(conversation_id=conversation.id, role="assistant", content=answer))
    db.commit()
    return list(db.scalars(select(AIMessage).where(AIMessage.conversation_id == conversation.id).order_by(AIMessage.id)).all())
