import enum
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import JSON, CheckConstraint, DateTime, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class SessionStatus(enum.StrEnum):
    CREATED = "CREATED"
    JOINED = "JOINED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    ENDED_BY_CANDIDATE = "ENDED_BY_CANDIDATE"
    FAILED = "FAILED"


FINAL_STATES = {SessionStatus.COMPLETED, SessionStatus.ENDED_BY_CANDIDATE, SessionStatus.FAILED}


class RoleProfile(Base):
    __tablename__ = "role_profile"
    __table_args__ = (
        CheckConstraint("duration_minutes > 0"),
        CheckConstraint("question_count > 0"),
        CheckConstraint("max_followups_per_question >= 0"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    role: Mapped[str] = mapped_column(String(100))
    experience_years: Mapped[int]
    topics: Mapped[list[str]] = mapped_column(JSON)
    duration_minutes: Mapped[int]
    question_count: Mapped[int]
    max_followups_per_question: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=now)
    questions: Mapped[list["Question"]] = relationship(order_by="Question.position", lazy="selectin")


class Question(Base):
    __tablename__ = "question"
    __table_args__ = (UniqueConstraint("profile_id", "position"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("role_profile.id"))
    position: Mapped[int]
    topic: Mapped[str] = mapped_column(String(100))
    text: Mapped[str] = mapped_column(Text)
    expected_concepts: Mapped[list[str]] = mapped_column(JSON)


class InterviewSession(Base):
    __tablename__ = "interview_session"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    candidate_ref: Mapped[str] = mapped_column(String(64))
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("role_profile.id"))
    profile_snapshot: Mapped[dict] = mapped_column(JSON)
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus, native_enum=False, length=32), default=SessionStatus.CREATED
    )
    end_reason: Mapped[str | None] = mapped_column(String(64))
    room_name: Mapped[str] = mapped_column(String(64), unique=True)
    consent_ai_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(default=now)
    joined_at: Mapped[datetime | None]
    started_at: Mapped[datetime | None]
    ended_at: Mapped[datetime | None]
    duration_seconds: Mapped[int | None]


class Speaker(enum.StrEnum):
    CANDIDATE = "CANDIDATE"
    INTERVIEWER = "INTERVIEWER"


class TurnKind(enum.StrEnum):
    GREETING = "GREETING"
    QUESTION = "QUESTION"
    FOLLOWUP = "FOLLOWUP"
    ANSWER = "ANSWER"
    REPEAT_REQUEST = "REPEAT_REQUEST"
    CLOSING = "CLOSING"


class Capability(enum.StrEnum):
    STT = "STT"
    LLM = "LLM"
    TTS = "TTS"


class Outcome(enum.StrEnum):
    OK = "OK"
    ERROR = "ERROR"
    TIMEOUT = "TIMEOUT"
    REFUSED = "REFUSED"


def _enum(kind):
    return Enum(kind, native_enum=False, length=32)


class ConversationTurn(Base):
    __tablename__ = "conversation_turn"
    __table_args__ = (UniqueConstraint("session_id", "sequence"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interview_session.id"))
    sequence: Mapped[int]
    speaker: Mapped[Speaker] = mapped_column(_enum(Speaker))
    kind: Mapped[TurnKind] = mapped_column(_enum(TurnKind))
    question_id: Mapped[uuid.UUID | None]
    text: Mapped[str] = mapped_column(Text)
    stt_confidence: Mapped[float | None]
    started_at: Mapped[datetime]
    ended_at: Mapped[datetime]


class ProviderUsage(Base):
    __tablename__ = "provider_usage"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interview_session.id"), index=True)
    turn_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("conversation_turn.id"))
    capability: Mapped[Capability] = mapped_column(_enum(Capability))
    provider: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(64))
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    cache_read_tokens: Mapped[int | None]
    audio_seconds: Mapped[float | None]
    characters: Mapped[int | None]
    latency_ms: Mapped[int | None]
    estimated_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    price_as_of: Mapped[date | None]
    attempt: Mapped[int] = mapped_column(default=1)
    outcome: Mapped[Outcome] = mapped_column(_enum(Outcome), default=Outcome.OK)
    created_at: Mapped[datetime] = mapped_column(default=now)


class Assessment(enum.StrEnum):
    STRONG = "STRONG"
    PARTIALLY_CORRECT = "PARTIALLY_CORRECT"
    INCORRECT = "INCORRECT"
    NOT_DEMONSTRATED = "NOT_DEMONSTRATED"
    NOT_ASSESSED = "NOT_ASSESSED"


class QuestionStatus(enum.StrEnum):
    NOT_ASKED = "NOT_ASKED"
    ASKED = "ASKED"
    ANSWERED = "ANSWERED"
    SKIPPED = "SKIPPED"


class AnswerEvaluation(Base):
    """Evaluation results only; transcript text stays in conversation_turn."""

    __tablename__ = "answer_evaluation"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interview_session.id"), index=True)
    question_id: Mapped[uuid.UUID]
    answer_turn_ids: Mapped[list[str]] = mapped_column(JSON)
    is_followup: Mapped[bool] = mapped_column(default=False)
    assessment: Mapped[Assessment] = mapped_column(_enum(Assessment))
    demonstrated_concepts: Mapped[list[str]] = mapped_column(JSON)
    missing_concepts: Mapped[list[str]] = mapped_column(JSON)
    rationale: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None]
    proposed_action: Mapped[str | None] = mapped_column(String(32))
    applied_action: Mapped[str | None] = mapped_column(String(32))
    follow_up_question: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(String(64))
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now)


class QuestionProgress(Base):
    __tablename__ = "question_progress"

    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interview_session.id"), primary_key=True)
    question_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    status: Mapped[QuestionStatus] = mapped_column(_enum(QuestionStatus), default=QuestionStatus.NOT_ASKED)
    followups_used: Mapped[int] = mapped_column(default=0)
    repeats_used: Mapped[int] = mapped_column(default=0)


class TurnLatency(Base):
    __tablename__ = "turn_latency"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("interview_session.id"), index=True)
    turn_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversation_turn.id"))
    speech_end_to_audio_ms: Mapped[int]
