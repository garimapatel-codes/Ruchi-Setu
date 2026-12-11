"""Website API: FSSAI status card and certificate upload (SRS FR-38)."""

from fastapi import APIRouter, HTTPException, UploadFile

from app.agents import read_certificate
from app.api.deps import Seller
from app.orchestrator import store
from app.tools import fssai

router = APIRouter(prefix="/api/seller", tags=["fssai"])

MAX_PHOTO_BYTES = 8 * 1024 * 1024


@router.get("/fssai")
def fssai_status(seller: Seller) -> dict:
    """Green tick, or the list of what is missing + guidance links."""
    return fssai.check(seller["id"]).model_dump()


@router.post("/certificate")
async def upload_certificate(photo: UploadFile, seller: Seller) -> dict:
    """Read the certificate photo, save what was read, and return the new FSSAI status."""
    image = await photo.read()
    if not image or len(image) > MAX_PHOTO_BYTES:
        raise HTTPException(422, "Please upload a photo under 8 MB.")

    read = read_certificate(image)
    if "ai_unavailable" in read.missing_fields:
        raise HTTPException(503, "Couldn't read the photo just now. Please try again in a minute.")
    if "not_a_certificate" in read.missing_fields:
        raise HTTPException(422, "That doesn't look like an FSSAI certificate.")
    if read.fssai_number is None:
        raise HTTPException(
            422, "Couldn't read the 14-digit number. Please upload a sharper photo."
        )

    store.save_certificate(seller["id"], read)
    check = fssai.check(seller["id"])
    store.set_fssai_verified(seller["id"], check.ok_to_label)
    return {"read": read.model_dump(), "status": check.model_dump()}
