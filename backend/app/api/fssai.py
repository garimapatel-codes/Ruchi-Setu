"""Website API: FSSAI status card and certificate upload (SRS FR-38)."""

from fastapi import APIRouter, HTTPException, UploadFile

from app.agents import read_certificate
from app.api.deps import Seller
from app.orchestrator import store
from app.tools import fssai

router = APIRouter(prefix="/api/seller", tags=["fssai"])

MAX_PHOTO_BYTES = 8 * 1024 * 1024
MIN_CERTIFICATE_CONFIDENCE = 0.8


@router.get("/fssai")
def fssai_status(seller: Seller) -> dict:
    """Green tick, or the list of what is missing + guidance links."""
    return fssai.check(seller["id"]).model_dump()


@router.post("/certificate")
async def upload_certificate(photo: UploadFile, seller: Seller) -> dict:
    """Read a certificate photo and save it only when extraction is sufficiently confident."""
    image = await photo.read()
    if not image or len(image) > MAX_PHOTO_BYTES:
        raise HTTPException(422, "Please upload a photo under 8 MB.")

    read = read_certificate(image)

    if "ai_unavailable" in read.missing_fields:
        raise HTTPException(
            503,
            "Couldn't read the photo just now. Please try again in a minute.",
        )

    if "not_a_certificate" in read.missing_fields:
        raise HTTPException(422, "That doesn't look like an FSSAI certificate.")

    if read.confidence < MIN_CERTIFICATE_CONFIDENCE:
        return {
            "manual_number_required": True,
            "message": (
                "We couldn't read your FSSAI certificate clearly enough. "
                "Please enter your 14-digit FSSAI number manually."
            ),
            "read": read.model_dump(),
        }

    if read.fssai_number is None:
        return {
            "manual_number_required": True,
            "message": (
                "We couldn't read the complete 14-digit FSSAI number. "
                "Please enter it manually."
            ),
            "read": read.model_dump(),
        }

    store.save_certificate(seller["id"], read)

    check = fssai.check(seller["id"])
    store.set_fssai_verified(seller["id"], check.ok_to_label)

    return {
        "manual_number_required": False,
        "read": read.model_dump(),
        "status": check.model_dump(),
    }