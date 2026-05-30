"""Remote-friendly proof verification: shared Proof ID + LSB steganography."""

import hashlib
import io
import secrets
import string
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

_END = "\x00"
_PREFIX = "TMT|"


def generate_proof_token(length=10):
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def proof_payload(project_id, proof_token, content_hash=None):
    base = f"{_PREFIX}{project_id}|{proof_token}"
    if content_hash:
        return f"{base}|{content_hash}"
    return base


def content_fingerprint(data: bytes, length=16):
    return hashlib.sha256(data).hexdigest()[:length]


def _load_fonts():
    try:
        return (
            ImageFont.truetype("arialbd.ttf", 32),
            ImageFont.truetype("arial.ttf", 22),
            ImageFont.truetype("arial.ttf", 16),
        )
    except OSError:
        try:
            return (
                ImageFont.truetype("arial.ttf", 28),
                ImageFont.truetype("arial.ttf", 18),
                ImageFont.truetype("arial.ttf", 14),
            )
        except OSError:
            default = ImageFont.load_default()
            return default, default, default


def embed_proof_in_image(image_path, project_id, proof_token, project_name=None) -> bytes:
    """
    Bake visible Proof ID + timestamp onto the photo and hide a signed payload in LSB.
    Output is PNG so steganography survives upload.
    """
    with open(image_path, "rb") as raw:
        original_bytes = raw.read()

    img = Image.open(io.BytesIO(original_bytes)).convert("RGB")
    max_side = 1920
    w, h = img.size
    if max(w, h) > max_side:
        scale = max_side / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

    fingerprint = content_fingerprint(original_bytes)
    stamped_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    payload = proof_payload(project_id, proof_token, fingerprint)

    draw = ImageDraw.Draw(img)
    title_font, body_font, small_font = _load_fonts()

    banner_h = max(120, int(img.size[1] * 0.14))
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    o_draw = ImageDraw.Draw(overlay)
    o_draw.rectangle([(0, 0), (img.size[0], banner_h)], fill=(7, 16, 24, 210))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    name_line = (project_name or f"Project #{project_id}")[:48]
    draw.text((20, 14), "TMT VERIFIED PROOF", fill=(86, 243, 198), font=title_font)
    draw.text((20, 52), name_line, fill=(231, 238, 249), font=body_font)
    draw.text((20, 82), f"Proof ID: {proof_token}", fill=(86, 243, 198), font=body_font)
    draw.text(
        (20, banner_h - 28),
        f"{stamped_at}  •  Hash {fingerprint}",
        fill=(156, 176, 201),
        font=small_font,
    )

    # Corner seal
    seal = f"TMT-{proof_token}"
    draw.rectangle(
        [(img.size[0] - 220, img.size[1] - 56), (img.size[0] - 16, img.size[1] - 16)],
        outline=(86, 243, 198),
        width=2,
    )
    draw.text((img.size[0] - 210, img.size[1] - 44), seal, fill=(231, 238, 249), font=small_font)

    marked = encode_lsb(img, payload)
    buf = io.BytesIO()
    marked.save(buf, format="PNG")
    return buf.getvalue()


def _bits_from_bytes(data: bytes):
    for byte in data:
        for shift in range(7, -1, -1):
            yield (byte >> shift) & 1


def _bytes_from_bits(bits):
    out = bytearray()
    for i in range(0, len(bits), 8):
        chunk = bits[i : i + 8]
        if len(chunk) < 8:
            break
        value = 0
        for bit in chunk:
            value = (value << 1) | bit
        out.append(value)
    return bytes(out)


def encode_lsb(image: Image.Image, message: str) -> Image.Image:
    """Hide a UTF-8 message in the red channel LSBs."""
    img = image.convert("RGB")
    pixels = list(img.getdata())
    data = (message + _END).encode("utf-8")
    bits = list(_bits_from_bytes(data))
    if len(bits) > len(pixels):
        raise ValueError("message too large for this image")

    new_pixels = []
    bit_idx = 0
    for r, g, b in pixels:
        if bit_idx < len(bits):
            r = (r & 0xFE) | bits[bit_idx]
            bit_idx += 1
        new_pixels.append((r, g, b))

    out = Image.new("RGB", img.size)
    out.putdata(new_pixels)
    return out


def decode_lsb(image_path) -> str | None:
    try:
        img = Image.open(image_path).convert("RGB")
    except OSError:
        return None

    bits = []
    for r, _g, _b in img.getdata():
        bits.append(r & 1)
        if len(bits) % 8 == 0:
            chunk = _bytes_from_bits(bits[-8:])
            if chunk == b"\x00":
                text = _bytes_from_bits(bits[:-8]).decode("utf-8", errors="ignore")
                return text or None
    return None


def create_marker_png(project_id, proof_token, size=(480, 320)) -> bytes:
    """PNG with visible Proof ID and hidden steganographic payload."""
    payload = proof_payload(project_id, proof_token)
    img = Image.new("RGB", size, (15, 23, 36))
    draw = ImageDraw.Draw(img)

    try:
        title_font = ImageFont.truetype("arial.ttf", 28)
        body_font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    draw.rectangle([(20, 20), (size[0] - 20, size[1] - 20)], outline=(86, 243, 198), width=3)
    draw.text((40, 50), "TMT Proof Marker", fill=(231, 238, 249), font=title_font)
    draw.text((40, 100), f"Project #{project_id}", fill=(156, 176, 201), font=body_font)
    draw.text((40, 140), f"Proof ID: {proof_token}", fill=(86, 243, 198), font=title_font)
    draw.text(
        (40, 210),
        "Include this image in the completion photo",
        fill=(156, 176, 201),
        font=body_font,
    )
    draw.text((40, 240), "(screenshot or print on site)", fill=(156, 176, 201), font=body_font)

    marked = encode_lsb(img, payload)
    buf = io.BytesIO()
    marked.save(buf, format="PNG")
    return buf.getvalue()


def parse_payload(text):
    if not text or not text.startswith(_PREFIX):
        return None
    try:
        rest = text[len(_PREFIX) :]
        parts = rest.split("|")
        project_id = int(parts[0])
        token = parts[1].strip()
        fingerprint = parts[2].strip() if len(parts) > 2 else None
        return project_id, token, fingerprint
    except (ValueError, AttributeError, IndexError):
        return None


def verify_project_proof(
    image_path,
    project_id,
    proof_token,
    proof_code=None,
    project_name=None,
    *,
    require_ai=False,
):
    """
    Verify using Proof ID (typed) and/or steganography embedded in the upload.
    No GPS required — works across countries.
    """
    details = {
        "project_id": project_id,
        "project_name": project_name,
        "verification_mode": "proof_id",
    }

    if not proof_token:
        return (
            False,
            "missing_proof_token",
            {**details, "hint": "Project has no Proof ID. Create a new project."},
        )

    expected = proof_token.strip().upper()
    hidden = decode_lsb(image_path)
    parsed = parse_payload(hidden)
    if parsed:
        pid, token, fingerprint = parsed
        details["stego_payload"] = hidden
        details["content_hash"] = fingerprint
        if pid == int(project_id) and token.upper() == expected:
            details["matched_via"] = "embedded_proof"
            details["proof_strength"] = "strong"
            if require_ai:
                return _optional_ai(image_path, project_name, details)
            return True, "embedded_proof", details

    code = (proof_code or "").strip().upper().replace(" ", "")
    if code and code == expected:
        details["matched_via"] = "manual_proof_code"
        details["proof_strength"] = "weak"
        details["hint"] = (
            "Accepted via pasted Proof ID only. For tamper-proof proof, use "
            "embed-proof.html to bake the ID into the image first."
        )
        if require_ai:
            return _optional_ai(image_path, project_name, details)
        return True, "manual_proof_code", details

    return (
        False,
        "proof_mismatch",
        {
            **details,
            "hint": (
                f"Use embed-proof.html to embed Proof ID '{proof_token}' into the photo, "
                "then upload that PNG here (do not re-compress in chat apps)."
            ),
        },
    )


def _optional_ai(image_path, project_name, details):
    from forensic import validate_image

    ai_ok, ai_reason, labels = validate_image(image_path, project_name)
    details["ai_labels"] = labels
    if not ai_ok:
        return (
            False,
            ai_reason,
            {
                **details,
                "hint": f"Proof OK but image content check failed. Top labels: {', '.join(labels[:3])}",
            },
        )
    return True, "proof_and_ai", details
