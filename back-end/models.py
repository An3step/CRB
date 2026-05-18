from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True)
    email = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    uploaded_files = relationship("UploadedFile", back_populates="user", cascade="all, delete-orphan")
    processing_requests = relationship("ProcessingRequest", back_populates="user", cascade="all, delete-orphan")
    saved_results = relationship("SavedResult", back_populates="user", cascade="all, delete-orphan")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token = Column(String(255), nullable=False, unique=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="sessions")


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger)
    mime_type = Column(String(100))
    upload_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    status = Column(
        String(20),
        nullable=False,
        server_default=text("'uploaded'"),
    )

    user = relationship("User", back_populates="uploaded_files")
    text_content = relationship("TextContent", back_populates="file", uselist=False, cascade="all, delete-orphan")
    processing_requests = relationship("ProcessingRequest", back_populates="file", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint(
            "status IN ('uploaded', 'processing', 'completed', 'error')",
            name="uploaded_files_status_check",
        ),
    )


class TextContent(Base):
    __tablename__ = "text_content"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    file_id = Column(BigInteger, ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=False, unique=True)
    content_text = Column(Text, nullable=False)
    char_count = Column(BigInteger)
    word_count = Column(BigInteger)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    file = relationship("UploadedFile", back_populates="text_content")


class ProcessingRequest(Base):
    __tablename__ = "processing_requests"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    file_id = Column(BigInteger, ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=False)
    request_type = Column(String(50), nullable=False)
    parameters = Column(JSONB)
    status = Column(
        String(20),
        nullable=False,
        server_default=text("'pending'"),
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))

    user = relationship("User", back_populates="processing_requests")
    file = relationship("UploadedFile", back_populates="processing_requests")
    result = relationship("ProcessingResult", back_populates="request", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint(
            "request_type IN ('summarization', 'legal_check', 'email_analysis')",
            name="request_type_check",
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed', 'cancelled')",
            name="processing_requests_status_check",
        ),
    )


class ProcessingResult(Base):
    __tablename__ = "processing_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    request_id = Column(BigInteger, ForeignKey("processing_requests.id", ondelete="CASCADE"), nullable=False, unique=True)
    result_type = Column(String(50), nullable=False)
    summary_text = Column(Text)
    processing_time = Column(BigInteger)
    confidence_score = Column(String(5))
    result_data = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    request = relationship("ProcessingRequest", back_populates="result")
    saved_results = relationship("SavedResult", back_populates="result", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint(
            "result_type IN ('summarization', 'legal_check', 'email_analysis')",
            name="result_type_check",
        ),
    )


class SavedResult(Base):
    __tablename__ = "saved_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    result_id = Column(BigInteger, ForeignKey("processing_results.id", ondelete="CASCADE"), nullable=False)
    saved_name = Column(String(255))
    tags = Column(JSONB)
    is_favorite = Column(Boolean, nullable=False, server_default=text("false"))
    saved_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="saved_results")
    result = relationship("ProcessingResult", back_populates="saved_results")

    __table_args__ = (UniqueConstraint("user_id", "result_id", name="unique_user_result_save"),)
