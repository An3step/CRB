from __future__ import annotations

import hashlib
import hmac
import io
import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import base64
import tempfile
import typer
from db import create_tables, drop_tables, create_database, drop_database
from dao import UserDAO, UserSessionDAO, UploadedFileDAO, TextContentDAO, ProcessingRequestDAO, ProcessingResultDAO, SavedResultDAO

logger = logging.getLogger('contentclr')
from file_parser import get_file_parser
from models import User
from ai_interfaces.legal_safe_summary import legal_summary
from ai_interfaces.styled_summary import stylistic_summary
from ai_interfaces.timelimit_conditional_length import quick_short_summary


JWT_EXPIRATION_SECONDS = 60 * 60 * 24


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class AuthResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    username: str
    email: str


class UserProfileResponse(BaseModel):
    username: str
    email: str


class ProcessingRequest(BaseModel):
    processing_type: str  # 'legal', 'styled', 'quick'
    options: dict = {}


class ProcessingResponse(BaseModel):
    result: str


class ProcessingResultResponse(BaseModel):
    id: int
    request_id: int
    result_type: str
    summary_text: str | None
    processing_time: int | None
    created_at: str


class SavedResultResponse(BaseModel):
    id: int
    result_id: int
    saved_name: str | None
    is_favorite: bool
    file_name: str
    result: str
    created_at: str


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_register_payload(payload: RegisterRequest) -> tuple[str, str, str]:
    username = payload.username.strip()
    email = normalize_email(payload.email)
    password = payload.password

    if len(username) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must contain at least 3 characters",
        )

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a valid email address",
        )

    if len(password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least 6 characters",
        )

    return username, email, password


def validate_login_payload(payload: LoginRequest) -> tuple[str, str]:
    username = payload.username.strip()
    password = payload.password

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username and password are required",
        )

    return username, password


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 150_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt_hex, digest_hex = password_hash.split("$", 1)
    except ValueError:
        return False

    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 150_000)
    return hmac.compare_digest(digest.hex(), digest_hex)


def create_session_token() -> str:
    return secrets.token_urlsafe(32)


def build_auth_response(user: User, session_token: str) -> AuthResponse:
    return AuthResponse(token=session_token, username=user.username, email=user.email)


def get_current_user(authorization: str | None) -> User:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization scheme",
        )

    session_dao = UserSessionDAO()
    try:
        # Автоматическая очистка просроченных сессий
        session_dao.revoke_expired(datetime.now(timezone.utc))

        session_record = session_dao.get_by_token(token)
        if session_record is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )

        if session_record.expires_at < datetime.now(timezone.utc):
            session_dao.delete(session_record)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
            )

        user = session_record.user
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User for this token was not found",
            )

        return user
    finally:
        session_dao.close()


app = FastAPI(title="ContentCLR Auth API")


@app.on_event("startup")
def on_startup() -> None:
    create_tables()


allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
allow_origins_env = os.getenv("ALLOW_ORIGINS")

if allow_origins_env:
    allow_origins_env = allow_origins_env.strip()
    if allow_origins_env == "*":
        allowed_origins = ["*"]
    else:
        allowed_origins.extend(
            origin.strip()
            for origin in allow_origins_env.split(",")
            if origin.strip()
        )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> AuthResponse:
    username, email, password = validate_register_payload(payload)

    user_dao = UserDAO()
    session_dao = UserSessionDAO()
    try:
        if user_dao.get_by_email(email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this email already exists",
            )

        if user_dao.get_by_username(username) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this username already exists",
            )

        user = user_dao.create(username=username, email=email, password_hash=hash_password(password))
        token = create_session_token()
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=JWT_EXPIRATION_SECONDS)
        session_dao.create(user_id=user.id, session_token=token, expires_at=expires_at)

        return build_auth_response(user, token)
    finally:
        user_dao.close()
        session_dao.close()


@app.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest) -> AuthResponse:
    login_identifier, password = validate_login_payload(payload)

    if '@' in login_identifier:
        login_identifier = normalize_email(login_identifier)

    user_dao = UserDAO()
    session_dao = UserSessionDAO()
    try:
        user = user_dao.get_by_username_or_email(login_identifier)
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        token = create_session_token()
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=JWT_EXPIRATION_SECONDS)
        session_dao.create(user_id=user.id, session_token=token, expires_at=expires_at)

        return build_auth_response(user, token)
    finally:
        user_dao.close()
        session_dao.close()


@app.get("/auth/me", response_model=UserProfileResponse)
def get_profile(authorization: str | None = Header(default=None)) -> UserProfileResponse:
    user = get_current_user(authorization)
    return UserProfileResponse(username=user.username, email=user.email)


@app.post("/auth/logout")
def logout(authorization: str | None = Header(default=None)) -> dict[str, str]:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization scheme",
        )

    session_dao = UserSessionDAO()
    try:
        session_record = session_dao.get_by_token(token)
        if session_record is not None:
            session_dao.delete(session_record)
        return {"message": "Logged out successfully"}
    finally:
        session_dao.close()


def map_processing_type_to_request_type(processing_type: str) -> str:
    """Map processing type to database request_type."""
    mapping = {
        "legal": "legal_check",
        "styled": "summarization",
        "quick": "summarization",
    }
    if processing_type not in mapping:
        raise HTTPException(status_code=400, detail="Unsupported processing type")
    return mapping[processing_type]


@app.post("/process-file", response_model=ProcessingResponse)
def process_file(
    file: UploadFile = File(...),
    processing_type: str = Form(default="legal"),
    style: str | None = Form(default=None),
    time_limit: int | None = Form(default=None),
    show_influential_parts: bool | None = Form(default=None),
    authorization: str | None = Header(default=None)
):
    user = get_current_user(authorization)

    _, ext = os.path.splitext(file.filename)
    parser = get_file_parser(ext)
    if not parser:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    file_content = io.BytesIO(file.file.read())
    text_chunks = [chunk.replace('\x00', '') for chunk in parser(file_content)]

    if processing_type == "legal":
        result = legal_summary(text_chunks)
        style_value = None
    elif processing_type == "styled":
        style_value = style or "деловой"
        result = stylistic_summary(
            text_chunks,
            style_value,
            bold_key_fragments=bool(show_influential_parts)
        )
    elif processing_type == "quick":
        result = quick_short_summary(
            text_chunks,
            time_limit_minutes=time_limit or 5,
            bold_key_fragments=bool(show_influential_parts)
        )
        style_value = None
    else:
        raise HTTPException(status_code=400, detail="Unsupported processing type")

    # Map processing type to database request_type
    request_type = map_processing_type_to_request_type(processing_type)

    uploaded_file_dao = UploadedFileDAO()
    text_content_dao = TextContentDAO()
    processing_request_dao = ProcessingRequestDAO()
    processing_result_dao = ProcessingResultDAO()

    try:
        uploaded_file = uploaded_file_dao.create(
            user_id=user.id,
            original_filename=file.filename,
            file_path="",
            file_size=len(file_content.getvalue()),
            mime_type=file.content_type,
        )

        text_content_dao.create(
            file_id=uploaded_file.id,
            content_text="\n".join(text_chunks),
            char_count=sum(len(chunk) for chunk in text_chunks),
            word_count=sum(len(chunk.split()) for chunk in text_chunks),
        )

        processing_request = processing_request_dao.create(
            user_id=user.id,
            file_id=uploaded_file.id,
            request_type=request_type,
            parameters={"style": style_value} if processing_type == "styled" else None,
        )
        processing_request_dao.mark_completed(processing_request)

        processing_result_dao.create(
            request_id=processing_request.id,
            result_type=request_type,
            summary_text=result,
            processing_time=0,
            confidence_score=None,
            result_data=None,
        )

        return ProcessingResponse(result=result)
    finally:
        uploaded_file_dao.close()
        text_content_dao.close()
        processing_request_dao.close()
        processing_result_dao.close()


def _read_bool_header(value: str | None) -> bool:
    return str(value).lower() in ('1', 'true', 'yes', 'on')


def _read_int_header(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _decode_base64_header(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        return base64.b64decode(value.encode('ascii')).decode('utf-8')
    except Exception:
        return value


_UPLOAD_TEMP_DIR = os.path.join(tempfile.gettempdir(), 'contentclr_uploads')


def _sanitize_upload_id(upload_id: str) -> str | None:
    if re.fullmatch(r'[A-Za-z0-9_-]{1,128}', upload_id):
        return upload_id
    return None


def _get_upload_temp_path(upload_id: str) -> str:
    os.makedirs(_UPLOAD_TEMP_DIR, exist_ok=True)
    return os.path.join(_UPLOAD_TEMP_DIR, upload_id)


@app.post("/process-file-chunk")
async def process_file_chunk(
    request: Request,
    authorization: str | None = Header(default=None)
):
    user = get_current_user(authorization)

    upload_id = request.headers.get('x-upload-id')
    if not upload_id:
        raise HTTPException(status_code=400, detail='Missing X-Upload-Id header')

    upload_id = _sanitize_upload_id(upload_id)
    if upload_id is None:
        raise HTTPException(status_code=400, detail='Invalid X-Upload-Id header')

    file_name = _decode_base64_header(request.headers.get('x-file-name'))
    if not file_name:
        raise HTTPException(status_code=400, detail='Missing X-File-Name header')

    chunk_index = _read_int_header(request.headers.get('x-chunk-index'))
    chunk_total = _read_int_header(request.headers.get('x-chunk-total'))
    if chunk_index is None or chunk_total is None:
        raise HTTPException(status_code=400, detail='Missing chunk index or total headers')

    processing_type = request.headers.get('x-processing-type', 'legal')
    style = request.headers.get('x-style')
    time_limit = _read_int_header(request.headers.get('x-time-limit'))
    show_influential_parts = _read_bool_header(request.headers.get('x-show-influential-parts'))
    is_final_chunk = request.headers.get('x-chunk-final') == 'true'

    temp_path = _get_upload_temp_path(upload_id)
    data = await request.body()

    if chunk_index == 0:
        with open(temp_path, 'wb') as temp_file:
            temp_file.write(data)
    else:
        if not os.path.exists(temp_path):
            raise HTTPException(status_code=400, detail='Upload session not initialized')
        with open(temp_path, 'ab') as temp_file:
            temp_file.write(data)

    if not is_final_chunk and chunk_index < chunk_total - 1:
        return {
            'status': 'chunk_received',
            'chunk_index': chunk_index,
            'chunks_total': chunk_total,
        }

    if chunk_index < chunk_total - 1:
        return {
            'status': 'chunk_received',
            'chunk_index': chunk_index,
            'chunks_total': chunk_total,
        }

    parser = get_file_parser(os.path.splitext(file_name)[1])
    if not parser:
        logger.warning('Unsupported file type for upload_id=%s file_name=%s', upload_id, file_name)
        raise HTTPException(status_code=400, detail='Unsupported file type')

    uploaded_file_dao = None
    text_content_dao = None
    processing_request_dao = None
    processing_result_dao = None
    with open(temp_path, 'rb') as temp_file:
        text_chunks = [chunk.replace('\x00', '') for chunk in parser(temp_file)]

    if not text_chunks:
        logger.warning('Parsed file contains no text chunks for upload_id=%s file_name=%s', upload_id, file_name)
        raise HTTPException(status_code=400, detail='Файл не содержит читаемого текста')

    uploaded_file_dao = UploadedFileDAO()
    text_content_dao = TextContentDAO()
    processing_request_dao = ProcessingRequestDAO()
    processing_result_dao = ProcessingResultDAO()

    uploaded_file = uploaded_file_dao.create(
        user_id=user.id,
        original_filename=file_name,
        file_path='',
        file_size=os.path.getsize(temp_path),
        mime_type='application/octet-stream',
    )

    text_content_dao.create(
        file_id=uploaded_file.id,
        content_text='\n'.join(text_chunks),
        char_count=sum(len(chunk) for chunk in text_chunks),
        word_count=sum(len(chunk.split()) for chunk in text_chunks),
    )

    request_type = map_processing_type_to_request_type(processing_type)
    style_value = style if style is not None else 'деловой'

    processing_request = processing_request_dao.create(
        user_id=user.id,
        file_id=uploaded_file.id,
        request_type=request_type,
        parameters={'style': style_value} if processing_type == 'styled' else None,
    )

    async def stream_generator():
        result_text = ''
        try:
            if processing_type == 'legal':
                from ai_interfaces.legal_safe_summary import stream_legal_summary
                generator = stream_legal_summary(text_chunks)
            elif processing_type == 'styled':
                from ai_interfaces.styled_summary import stream_stylistic_summary
                generator = stream_stylistic_summary(text_chunks, style_value, show_influential_parts)
            elif processing_type == 'quick':
                from ai_interfaces.timelimit_conditional_length import stream_quick_short_summary
                generator = stream_quick_short_summary(text_chunks, time_limit or 5, show_influential_parts)
            else:
                raise HTTPException(status_code=400, detail='Unsupported processing type')

            for partial in generator:
                result_text += partial
                # yield bytes to ensure immediate chunked transfer to client
                yield partial.encode('utf-8')
        except Exception as exc:
            logger.exception(
                'AI summarization failed for upload_id=%s file_name=%s processing_type=%s chunk_index=%s chunk_total=%s',
                upload_id,
                file_name,
                processing_type,
                chunk_index,
                chunk_total,
            )
            if result_text:
                warning = '\n\n⚠️ Модель выдала ошибку. Возвращаю доступный частичный результат.\n'
                result_text += warning
                yield warning.encode('utf-8')
            else:
                raise HTTPException(
                    status_code=500,
                    detail='AI processing failed before any partial result could be generated. See server logs for details.',
                ) from exc
        finally:
            processing_request_dao.mark_completed(processing_request)
            processing_result_dao.create(
                request_id=processing_request.id,
                result_type=request_type,
                summary_text=result_text or None,
                processing_time=0,
                confidence_score=None,
                result_data=None,
            )
            for dao in (uploaded_file_dao, text_content_dao, processing_request_dao, processing_result_dao):
                if dao is not None:
                    dao.close()
            try:
                os.unlink(temp_path)
            except OSError:
                pass

    return StreamingResponse(stream_generator(), media_type='text/plain; charset=utf-8', headers={"X-Accel-Buffering": "no"})
    


@app.post("/process-file-stream")
async def process_file_stream(
    request: Request,
    authorization: str | None = Header(default=None)
):
    user = get_current_user(authorization)

    processing_type = request.headers.get('x-processing-type', 'legal')
    style = request.headers.get('x-style')
    time_limit = _read_int_header(request.headers.get('x-time-limit'))
    show_influential_parts = _read_bool_header(request.headers.get('x-show-influential-parts'))
    file_name = _decode_base64_header(request.headers.get('x-file-name'))

    if not file_name:
        raise HTTPException(status_code=400, detail='Missing X-File-Name header')

    _, ext = os.path.splitext(file_name)
    parser = get_file_parser(ext)
    if not parser:
        raise HTTPException(status_code=400, detail='Unsupported file type')

    temp_file = tempfile.NamedTemporaryFile(delete=False)
    try:
        async for chunk in request.stream():
            if chunk:
                temp_file.write(chunk)
        temp_file.flush()
        temp_file.seek(0)

        text_chunks = list(parser(temp_file))
        if not text_chunks:
            raise HTTPException(status_code=400, detail='Файл не содержит читаемого текста')

        uploaded_file_dao = UploadedFileDAO()
        text_content_dao = TextContentDAO()
        processing_request_dao = ProcessingRequestDAO()
        processing_result_dao = ProcessingResultDAO()

        uploaded_file = uploaded_file_dao.create(
            user_id=user.id,
            original_filename=file_name,
            file_path="",
            file_size=os.path.getsize(temp_file.name),
            mime_type="application/octet-stream",
        )

        text_content_dao.create(
            file_id=uploaded_file.id,
            content_text="\n".join(text_chunks),
            char_count=sum(len(chunk) for chunk in text_chunks),
            word_count=sum(len(chunk.split()) for chunk in text_chunks),
        )

        request_type = map_processing_type_to_request_type(processing_type)
        style_value = style if style is not None else 'деловой'

        processing_request = processing_request_dao.create(
            user_id=user.id,
            file_id=uploaded_file.id,
            request_type=request_type,
            parameters={"style": style_value} if processing_type == 'styled' else None,
        )

        async def stream_generator():
            result_text = ''
            try:
                if processing_type == 'legal':
                    from ai_interfaces.legal_safe_summary import stream_legal_summary

                    for partial in stream_legal_summary(text_chunks):
                        result_text += partial
                        yield partial
                elif processing_type == 'styled':
                    from ai_interfaces.styled_summary import stream_stylistic_summary

                    for partial in stream_stylistic_summary(text_chunks, style_value, show_influential_parts):
                        result_text += partial
                        yield partial
                elif processing_type == 'quick':
                    from ai_interfaces.timelimit_conditional_length import stream_quick_short_summary

                    for partial in stream_quick_short_summary(text_chunks, time_limit or 5, show_influential_parts):
                        result_text += partial
                        yield partial
                else:
                    raise HTTPException(status_code=400, detail='Unsupported processing type')
            except Exception as exc:
                if result_text:
                    warning = '\n\n⚠️ Модель выдала ошибку. Возвращаю доступный частичный результат.\n'
                    yield warning
                    result_text = result_text + warning
                else:
                    raise
            finally:
                processing_request_dao.mark_completed(processing_request)
                processing_result_dao.create(
                    request_id=processing_request.id,
                    result_type=request_type,
                    summary_text=result_text or None,
                    processing_time=0,
                    confidence_score=None,
                    result_data=None,
                )
                uploaded_file_dao.close()
                text_content_dao.close()
                processing_request_dao.close()
                processing_result_dao.close()

        return StreamingResponse(stream_generator(), media_type='text/plain')
    finally:
        temp_file.close()
        try:
            os.unlink(temp_file.name)
        except OSError:
            pass


@app.get("/results", response_model=list[SavedResultResponse])
def get_user_results(authorization: str | None = Header(default=None)):
    """Get all processing results for the current user, sorted by favorite first."""
    user = get_current_user(authorization)

    processing_request_dao = ProcessingRequestDAO()
    processing_result_dao = ProcessingResultDAO()
    saved_result_dao = SavedResultDAO()
    uploaded_file_dao = UploadedFileDAO()

    try:
        requests = processing_request_dao.list_by_user(user.id)
        results = []

        for req in requests:
            proc_result = processing_result_dao.get_by_request_id(req.id)
            if not proc_result:
                continue

            uploaded_file = uploaded_file_dao.get_by_id(req.file_id)
            if not uploaded_file:
                continue

            saved_result = saved_result_dao.get_by_user_and_result(user.id, proc_result.id)

            results.append(
                SavedResultResponse(
                    id=saved_result.id if saved_result else proc_result.id,
                    result_id=proc_result.id,
                    saved_name=saved_result.saved_name if saved_result else None,
                    is_favorite=saved_result.is_favorite if saved_result else False,
                    file_name=uploaded_file.original_filename,
                    result=proc_result.summary_text or "",
                    created_at=proc_result.created_at.isoformat() if proc_result.created_at else "",
                )
            )

        results.sort(key=lambda x: x.is_favorite, reverse=True)
        return results
    finally:
        processing_request_dao.close()
        processing_result_dao.close()
        saved_result_dao.close()
        uploaded_file_dao.close()


@app.patch("/results/{result_id}/favorite")
def toggle_result_favorite(result_id: int, authorization: str | None = Header(default=None)):
    """Toggle favorite status for a result."""
    user = get_current_user(authorization)

    processing_result_dao = ProcessingResultDAO()
    saved_result_dao = SavedResultDAO()

    try:
        proc_result = processing_result_dao.get_by_id(result_id)
        if not proc_result:
            raise HTTPException(status_code=404, detail="Result not found")

        saved_result = saved_result_dao.get_by_user_and_result(user.id, result_id)

        if saved_result:
            saved_result.is_favorite = not saved_result.is_favorite
            saved_result_dao.commit()
        else:
            saved_result_dao.create(
                user_id=user.id,
                result_id=result_id,
                is_favorite=True,
            )

        return {"message": "Success", "is_favorite": saved_result.is_favorite if saved_result else True}
    finally:
        processing_result_dao.close()
        saved_result_dao.close()


@app.delete("/results/{result_id}")
def delete_result(result_id: int, authorization: str | None = Header(default=None)):
    """Delete a result and its processing history."""
    user = get_current_user(authorization)

    processing_request_dao = ProcessingRequestDAO()
    processing_result_dao = ProcessingResultDAO()
    saved_result_dao = SavedResultDAO()

    try:
        proc_result = processing_result_dao.get_by_id(result_id)
        if not proc_result:
            raise HTTPException(status_code=404, detail="Result not found")

        proc_request = processing_request_dao.get_by_id(proc_result.request_id)
        if not proc_request or proc_request.user_id != user.id:
            raise HTTPException(status_code=404, detail="Result not found")

        saved_result = saved_result_dao.get_by_user_and_result(user.id, result_id)
        if saved_result:
            saved_result_dao.delete(saved_result)

        processing_request_dao.delete(proc_request)
        return {"message": "Result deleted successfully"}
    finally:
        processing_request_dao.close()
        processing_result_dao.close()
        saved_result_dao.close()


cli = typer.Typer()

@cli.command()
def migrate_create():
    """Create the database and tables."""
    create_database()
    create_tables()

@cli.command()
def migrate_drop():
    """Drop the database and tables."""
    drop_tables()
    drop_database()

if __name__ == "__main__":
    cli()
