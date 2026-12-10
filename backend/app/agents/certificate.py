"""Certificate reader: FSSAI details from a photo of the registration/licence.

Uses a Groq vision model (Lyzr is not used here). Every number is checked again in
code: a number that is not exactly 14 digits is thrown away, never "fixed".
"""

import re
from datetime import date

from pydantic import ValidationError

from app.agents import groq_client
from app.agents.groq_client import GroqError
from app.agents.intake import _clean
from app.agents.llm import prompt
from app.models import CertificateRead


def _failed(reason: str) -> CertificateRead:
    return CertificateRead(missing_fields=[reason], confidence=0.0)


def _check(read: CertificateRead) -> CertificateRead:
    missing = list(read.missing_fields)

    def need(field: str) -> None:
        if field not in missing:
            missing.append(field)

    number = re.sub(r"\D", "", read.fssai_number or "")
    if len(number) != 14:
        number = None
        need("fssai_number")

    valid_until = read.valid_until
    try:
        if valid_until:
            date.fromisoformat(valid_until)
    except ValueError:
        valid_until = None
    if not valid_until:
        need("valid_until")

    return read.model_copy(
        update={"fssai_number": number, "valid_until": valid_until, "missing_fields": missing}
    )


def read_certificate(image: bytes) -> CertificateRead:
    """Read FSSAI number, name, address, type and validity from a certificate photo"""
    try:
        raw = groq_client.chat(
            prompt("certificate"),
            groq_client.image_content("Read this FSSAI certificate.", image),
            json_mode=True,
            vision=True,
        )
    except GroqError:
        return _failed("ai_unavailable")

    for candidate in (raw, _clean(raw)):
        try:
            read = CertificateRead.model_validate_json(candidate)
            break
        except ValidationError:
            continue
    else:
        return _failed("unreadable")

    if "not_a_certificate" in read.missing_fields:
        return _failed("not_a_certificate")
    return _check(read)
