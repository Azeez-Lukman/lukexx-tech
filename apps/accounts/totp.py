"""Pure-Python RFC 6238 TOTP helper (zero external dependencies)."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret() -> str:
    """Return a 160-bit Base32-encoded secret (compatible with Google Authenticator / Authy)."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _normalize_secret(secret: str) -> bytes:
    clean = secret.strip().replace(" ", "").upper()
    padding = "=" * ((8 - len(clean) % 8) % 8)
    return base64.b32decode(clean + padding, casefold=True)


def generate_totp_code(secret: str, *, for_time: int | None = None, step: int = 30, digits: int = 6) -> str:
    """Compute the 6-digit TOTP code for the given Unix timestamp."""
    if for_time is None:
        for_time = int(time.time())
    counter = int(for_time // step)
    key = _normalize_secret(secret)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**digits)
    return f"{code_int:0{digits}d}"


def verify_totp_code(
    secret: str,
    code: str,
    *,
    window: int = 1,
    step: int = 30,
    digits: int = 6,
    last_used_timestep: int | None = None,
) -> tuple[bool, int | None]:
    """Validate a TOTP code with ±window clock skew tolerance and replay protection.

    Returns (is_valid, matched_timestep).
    """
    clean_code = (code or "").strip().replace(" ", "")
    if len(clean_code) != digits or not clean_code.isdigit():
        return False, None

    now_step = int(time.time() // step)
    for offset in range(-window, window + 1):
        candidate_step = now_step + offset
        if last_used_timestep is not None and candidate_step <= last_used_timestep:
            continue
        expected = generate_totp_code(secret, for_time=candidate_step * step, step=step, digits=digits)
        if hmac.compare_digest(expected, clean_code):
            return True, candidate_step
    return False, None


def get_totp_uri(secret: str, email: str, issuer: str = "Lukexx Technology") -> str:
    """Return an otpauth:// URI for authenticator apps."""
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(issuer)}&digits=6&period=30"
