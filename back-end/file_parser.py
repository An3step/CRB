import io
import re
from typing import Generator
import PyPDF2
from docx import Document

NULL_CHAR_PATTERN = re.compile(r"\x00")

def sanitize_text(text: str) -> str:
    if not text:
        return text
    return NULL_CHAR_PATTERN.sub('', text)


def parse_pdf_stream(file_stream: io.BytesIO) -> Generator[str, None, None]:
    """Парсит PDF файл потоково, возвращая текст по страницам."""
    pdf_reader = PyPDF2.PdfReader(file_stream)
    for page in pdf_reader.pages:
        text = page.extract_text() or ''
        text = sanitize_text(text)
        if text.strip():
            yield text


def parse_docx_stream(file_stream: io.BytesIO) -> Generator[str, None, None]:
    """Парсит DOCX файл, возвращая текст по параграфам."""
    doc = Document(file_stream)
    for para in doc.paragraphs:
        text = sanitize_text(para.text.strip())
        if text:
            yield text


def parse_text_file(file_stream: io.BytesIO, chunk_size: int = 1024) -> Generator[str, None, None]:
    """Парсит текстовый файл, возвращая текст по чанкам."""
    while True:
        chunk = file_stream.read(chunk_size).decode('utf-8', errors='ignore')
        if not chunk:
            break
        chunk = sanitize_text(chunk)
        if chunk:
            yield chunk

def get_file_parser(file_extension: str):
    """Возвращает соответствующую функцию парсера по расширению файла."""
    parsers = {
        '.pdf': parse_pdf_stream,
        '.docx': parse_docx_stream,
        '.docm': parse_docx_stream,
        '.dotx': parse_docx_stream,
        '.dotm': parse_docx_stream,
        '.txt': parse_text_file,
    }
    return parsers.get(file_extension.lower())