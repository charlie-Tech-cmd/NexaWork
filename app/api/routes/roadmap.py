from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_organization, get_current_user, require_permission
from app.db.session import get_db
from app.models.ai import AIConversation, AIMessage
from app.models.meeting import Meeting, MeetingParticipant
from app.models.notification import Notification
from app.models.audit_log import AuditLog
from app.models.organization import Organization
from app.models.user import User
from app.schemas.roadmap import (
    AIConversationCreate,
    AIConversationResponse,
    AIMessageCreate,
    AIMessageResponse,
    MeetingCreate,
    MeetingParticipantResponse,
    MeetingRemoveParticipant,
    MeetingResponse,
    NotificationResponse,
)
from app.services.roadmap_service import (
    ask_ai,
    create_ai_conversation,
    create_meeting,
    remove_meeting_participant,
    transition_meeting,
)


router = APIRouter(prefix="/api/v1", tags=["roadmap"])


@router.post("/meetings", response_model=MeetingResponse, status_code=201)
def post_meeting(payload: MeetingCreate, current_user: User = Depends(require_permission("MEETING_CREATE")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    try:
        return create_meeting(db, org.id, current_user.id, payload)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/meetings", response_model=list[MeetingResponse])
def get_meetings(current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    meetings = db.scalars(select(Meeting).where(Meeting.organization_id == org.id).order_by(Meeting.starts_at.desc()).limit(100)).all()
    return meetings


@router.post("/meetings/{meeting_id}/start", response_model=MeetingResponse)
def start_meeting(meeting_id: int, current_user: User = Depends(require_permission("MEETING_START")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    try:
        return transition_meeting(db, org.id, meeting_id, current_user.id, "active")
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.post("/meetings/{meeting_id}/end", response_model=MeetingResponse)
def end_meeting(meeting_id: int, current_user: User = Depends(require_permission("MEETING_END")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    try:
        return transition_meeting(db, org.id, meeting_id, current_user.id, "completed")
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.get("/meetings/{meeting_id}/participants", response_model=list[MeetingParticipantResponse])
def meeting_participants(meeting_id: int, current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    meeting = db.scalar(select(Meeting).where(Meeting.id == meeting_id, Meeting.organization_id == org.id))
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    participants = db.scalars(select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id, MeetingParticipant.organization_id == org.id)).all()
    return participants


@router.post("/meetings/{meeting_id}/participants/{participant_id}/remove", status_code=204)
def remove_participant(meeting_id: int, participant_id: int, payload: MeetingRemoveParticipant, current_user: User = Depends(require_permission("MEETING_REMOVE_PARTICIPANT")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    try:
        remove_meeting_participant(db, org.id, meeting_id, current_user.id, participant_id, payload.blocked_rejoin)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


@router.get("/notifications", response_model=list[NotificationResponse])
def get_notifications(current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    return db.scalars(select(Notification).where(
        Notification.organization_id == org.id,
        Notification.user_id == current_user.id,
    ).order_by(Notification.created_at.desc()).limit(100)).all()


@router.post("/notifications/{notification_id}/read", response_model=NotificationResponse)
def read_notification(notification_id: int, current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    notification = db.scalar(select(Notification).where(Notification.id == notification_id, Notification.organization_id == org.id, Notification.user_id == current_user.id))
    if notification is None:
        raise HTTPException(404, "Notification not found")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


@router.post("/ai/conversations", response_model=AIConversationResponse, status_code=201)
def post_ai_conversation(payload: AIConversationCreate, current_user: User = Depends(require_permission("AI_ASSISTANT_USE")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    return create_ai_conversation(db, org.id, current_user.id, payload.title)


@router.get("/ai/conversations", response_model=list[AIConversationResponse])
def get_ai_conversations(current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    return db.scalars(select(AIConversation).where(AIConversation.organization_id == org.id, AIConversation.user_id == current_user.id).order_by(AIConversation.created_at.desc())).all()


@router.post("/ai/conversations/{conversation_id}/messages", response_model=list[AIMessageResponse])
def post_ai_message(conversation_id: int, payload: AIMessageCreate, current_user: User = Depends(require_permission("AI_ASSISTANT_USE")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    try:
        return ask_ai(db, org.id, current_user.id, conversation_id, payload.content)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/ai/conversations/{conversation_id}/messages", response_model=list[AIMessageResponse])
def get_ai_messages(conversation_id: int, current_user: User = Depends(get_current_user), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    conversation = db.scalar(select(AIConversation).where(AIConversation.id == conversation_id, AIConversation.organization_id == org.id, AIConversation.user_id == current_user.id))
    if conversation is None:
        raise HTTPException(404, "AI conversation not found")
    return db.scalars(select(AIMessage).where(AIMessage.conversation_id == conversation.id).order_by(AIMessage.id)).all()


@router.get("/audit")
def get_audit_logs(current_user: User = Depends(require_permission("AUDIT_LOG_VIEW")), org: Organization = Depends(get_current_organization), db: Session = Depends(get_db)):
    logs = db.scalars(select(AuditLog).where(
        AuditLog.organization_id == org.id,
    ).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return [
        {
            "id": log.id,
            "actor_user_id": log.user_id,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "details": log.details,
            "created_at": log.created_at,
        }
        for log in logs
    ]
