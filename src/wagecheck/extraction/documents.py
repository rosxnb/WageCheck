"""Reads text out of an uploaded file."""

import io

from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
MAX_CHARACTERS = 30_000


class DocumentError(ValueError):
    """The file cannot be used. The message is written for the person who uploaded it."""


def read_document(content: bytes) -> str:
    if len(content) > MAX_BYTES:
        raise DocumentError("The file is larger than 5 MB.")
    text = _read_pdf(content) if content.startswith(b"%PDF") else _read_text(content)
    return clean_text(text)


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\x00", "").strip()
    if not text:
        raise DocumentError("The document has no text.")
    if len(text) > MAX_CHARACTERS:
        raise DocumentError(f"The document is longer than {MAX_CHARACTERS:,} characters.")
    return text


def _read_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise DocumentError("The PDF is password protected.")
        if len(reader.pages) > MAX_PAGES:
            raise DocumentError(f"The PDF has more than {MAX_PAGES} pages.")
        text = "\n\n".join(page.extract_text() for page in reader.pages)
    except DocumentError:
        raise
    except Exception as error:
        # A damaged file can break the parser anywhere, with errors that are not its own type.
        raise DocumentError("The PDF could not be read.") from error
    if not text.strip():
        raise DocumentError(
            "The PDF has no text, so it is probably a scan. Paste the text instead."
        )
    return text


def _read_text(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise DocumentError("Only PDF and plain text files can be read.") from error
