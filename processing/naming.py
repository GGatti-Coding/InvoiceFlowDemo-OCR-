"""PDF file naming.

PLACEHOLDER convention - change NAME_TEMPLATE (or set the PDF_NAME_TEMPLATE env
var) when the real convention is decided. Available fields:

    {date}       received date, YYYY-MM-DD
    {time}       received time, HHMMSS
    {timestamp}  YYYYMMDD-HHMMSS
    {sender}     sender name/email, sanitised
    {recipient}  recipient, sanitised
    {subject}    subject, sanitised
"""
import os
import re
import unicodedata
from email.utils import parseaddr

NAME_TEMPLATE = "{date} {sender} {subject}"
MAX_PART_LENGTH = 50


def _slug(value, fallback):
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-")
    return value[:MAX_PART_LENGTH].strip("-") or fallback


def build_filename(payload, received_at, directory=None):
    """Return a safe, unique '<name>.pdf' following the naming template."""
    template = os.getenv("PDF_NAME_TEMPLATE", NAME_TEMPLATE)
    name, address = parseaddr(payload.get("from") or "")
    _, rcpt_address = parseaddr(payload.get("to") or "")

    fields = {
        "date": received_at.strftime("%Y-%m-%d"),
        "time": received_at.strftime("%H%M%S"),
        "timestamp": received_at.strftime("%Y%m%d-%H%M%S"),
        "sender": _slug(name or address or payload.get("from"), "unknown-sender"),
        "recipient": _slug(rcpt_address or payload.get("to"), "unknown-recipient"),
        "subject": _slug(payload.get("subject"), "no-subject"),
    }
    try:
        base = template.format(**fields)
    except (KeyError, IndexError, ValueError):
        base = NAME_TEMPLATE.format(**fields)

    base = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip(".-") or "email"
    if directory is None:
        return f"{base}.pdf"

    # Never overwrite an existing file: add -2, -3, ...
    candidate, counter = f"{base}.pdf", 2
    while os.path.exists(os.path.join(directory, candidate)):
        candidate = f"{base}-{counter}.pdf"
        counter += 1
    return candidate
