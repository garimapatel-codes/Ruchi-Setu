from app.models import CertificateRead


def read_certificate(image: bytes) -> CertificateRead:
    """Read FSSAI number, name, address, type and validity from a certificate photo"""
    raise NotImplementedError
