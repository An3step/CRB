from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from db import SessionLocal
from models import (
    ProcessingRequest,
    ProcessingResult,
    SavedResult,
    TextContent,
    UploadedFile,
    User,
    UserSession,
)


class BaseDAO:
    def __init__(self, session: Session | None = None):
        self.session = session or SessionLocal()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def close(self) -> None:
        self.session.close()


class UserDAO(BaseDAO):
    def create(self, username: str, email: str, password_hash: str) -> User:
        user = User(username=username, email=email, password_hash=password_hash)
        self.session.add(user)
        self.commit()
        return user

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.query(User).filter(User.email == email).one_or_none()

    def get_by_username(self, username: str) -> User | None:
        return self.session.query(User).filter(User.username == username).one_or_none()

    def get_by_email(self, email: str) -> User | None:
        return self.session.query(User).filter(User.email == email).one_or_none()

    def get_by_username_or_email(self, identifier: str) -> User | None:
        user = self.get_by_username(identifier)
        if user is not None:
            return user
        return self.get_by_email(identifier)

    def delete(self, user: User) -> None:
        self.session.delete(user)
        self.commit()


class UserSessionDAO(BaseDAO):
    def create(self, user_id: int, session_token: str, expires_at: datetime) -> UserSession:
        session_record = UserSession(user_id=user_id, session_token=session_token, expires_at=expires_at)
        self.session.add(session_record)
        self.commit()
        return session_record

    def get_by_token(self, session_token: str) -> UserSession | None:
        return self.session.query(UserSession).filter(UserSession.session_token == session_token).one_or_none()

    def delete(self, session_record: UserSession) -> None:
        self.session.delete(session_record)
        self.commit()

    def revoke_expired(self, now: datetime) -> int:
        expired = self.session.query(UserSession).filter(UserSession.expires_at < now).all()
        count = len(expired)
        for record in expired:
            self.session.delete(record)
        self.commit()
        return count


class UploadedFileDAO(BaseDAO):
    def create(
        self,
        user_id: int,
        original_filename: str,
        file_path: str,
        file_size: int | None = None,
        mime_type: str | None = None,
    ) -> UploadedFile:
        uploaded_file = UploadedFile(
            user_id=user_id,
            original_filename=original_filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
        )
        self.session.add(uploaded_file)
        self.commit()
        return uploaded_file

    def get_by_id(self, file_id: int) -> UploadedFile | None:
        return self.session.get(UploadedFile, file_id)

    def list_by_user(self, user_id: int) -> list[UploadedFile]:
        return self.session.query(UploadedFile).filter(UploadedFile.user_id == user_id).all()

    def update_status(self, uploaded_file: UploadedFile, status: str) -> UploadedFile:
        uploaded_file.status = status
        self.commit()
        return uploaded_file


class TextContentDAO(BaseDAO):
    def create(
        self,
        file_id: int,
        content_text: str,
        char_count: int | None = None,
        word_count: int | None = None,
    ) -> TextContent:
        text_content = TextContent(
            file_id=file_id,
            content_text=content_text,
            char_count=char_count,
            word_count=word_count,
        )
        self.session.add(text_content)
        self.commit()
        return text_content

    def get_by_file_id(self, file_id: int) -> TextContent | None:
        return self.session.query(TextContent).filter(TextContent.file_id == file_id).one_or_none()


class ProcessingRequestDAO(BaseDAO):
    def create(
        self,
        user_id: int,
        file_id: int,
        request_type: str,
        parameters: Any | None = None,
    ) -> ProcessingRequest:
        request = ProcessingRequest(
            user_id=user_id,
            file_id=file_id,
            request_type=request_type,
            parameters=parameters,
        )
        self.session.add(request)
        self.commit()
        return request

    def get_by_id(self, request_id: int) -> ProcessingRequest | None:
        return self.session.get(ProcessingRequest, request_id)

    def list_by_user(self, user_id: int) -> list[ProcessingRequest]:
        return self.session.query(ProcessingRequest).filter(ProcessingRequest.user_id == user_id).all()

    def update_status(self, request: ProcessingRequest, status: str) -> ProcessingRequest:
        request.status = status
        self.commit()
        return request

    def mark_started(self, request: ProcessingRequest) -> ProcessingRequest:
        request.status = "processing"
        request.started_at = datetime.utcnow()
        self.commit()
        return request

    def mark_completed(self, request: ProcessingRequest) -> ProcessingRequest:
        request.status = "completed"
        request.completed_at = datetime.utcnow()
        self.commit()
        return request

    def delete(self, request: ProcessingRequest) -> None:
        self.session.delete(request)
        self.commit()


class ProcessingResultDAO(BaseDAO):
    def create(
        self,
        request_id: int,
        result_type: str,
        summary_text: str | None = None,
        processing_time: int | None = None,
        confidence_score: float | None = None,
        result_data: Any | None = None,
    ) -> ProcessingResult:
        confidence_value = None
        if confidence_score is not None:
            confidence_value = f"{confidence_score:.2f}"

        result = ProcessingResult(
            request_id=request_id,
            result_type=result_type,
            summary_text=summary_text,
            processing_time=processing_time,
            confidence_score=confidence_value,
            result_data=result_data,
        )
        self.session.add(result)
        self.commit()
        return result

    def get_by_id(self, result_id: int) -> ProcessingResult | None:
        return self.session.get(ProcessingResult, result_id)

    def get_by_request_id(self, request_id: int) -> ProcessingResult | None:
        return self.session.query(ProcessingResult).filter(ProcessingResult.request_id == request_id).one_or_none()


class SavedResultDAO(BaseDAO):
    def create(
        self,
        user_id: int,
        result_id: int,
        saved_name: str | None = None,
        tags: Any | None = None,
        is_favorite: bool = False,
    ) -> SavedResult:
        saved_result = SavedResult(
            user_id=user_id,
            result_id=result_id,
            saved_name=saved_name,
            tags=tags,
            is_favorite=is_favorite,
        )
        self.session.add(saved_result)
        self.commit()
        return saved_result

    def get_by_user_and_result(self, user_id: int, result_id: int) -> SavedResult | None:
        return (
            self.session.query(SavedResult)
            .filter(SavedResult.user_id == user_id, SavedResult.result_id == result_id)
            .one_or_none()
        )

    def delete(self, saved_result: SavedResult) -> None:
        self.session.delete(saved_result)
        self.commit()
