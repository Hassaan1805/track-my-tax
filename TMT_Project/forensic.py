"""Forensic helpers: proof-based verification (default) and legacy GPS+AI."""

import os

import exifread
import numpy as np

from proof import verify_project_proof

_MODEL = None


def _get_model():
    global _MODEL
    if _MODEL is None:
        from tensorflow.keras.applications import MobileNetV2

        _MODEL = MobileNetV2(weights="imagenet")
    return _MODEL


def extract_gps(image_path):
    with open(image_path, "rb") as f:
        tags = exifread.process_file(f)

    if "GPS GPSLatitude" not in tags:
        return None

    lat_ref = str(tags.get("GPS GPSLatitudeRef", b"N"))
    lon_ref = str(tags.get("GPS GPSLongitudeRef", b"E"))
    lat = tags["GPS GPSLatitude"]
    lon = tags["GPS GPSLongitude"]

    def dms_to_decimal(dms, ref):
        degrees = dms.values[0].num / dms.values[0].den
        minutes = dms.values[1].num / dms.values[1].den
        seconds = dms.values[2].num / dms.values[2].den
        decimal = degrees + minutes / 60 + seconds / 3600
        if ref in ["S", "W"]:
            decimal = -decimal
        return decimal

    return dms_to_decimal(lat, lat_ref), dms_to_decimal(lon, lon_ref)


_BASE_KEYWORDS = [
    "solar",
    "panel",
    "computer",
    "monitor",
    "laptop",
    "keyboard",
    "screen",
    "equipment",
    "machine",
    "lab",
    "office",
    "water",
    "network",
    "router",
    "server",
    "health",
    "clinic",
]


def _keywords_for_project(project_name):
    name = (project_name or "").lower()
    extra = []
    if any(w in name for w in ("computer", "lab", "pc", "it")):
        extra.extend(["computer", "monitor", "laptop", "keyboard", "screen"])
    if any(w in name for w in ("solar", "panel", "energy")):
        extra.extend(["solar", "panel", "sun", "power"])
    return list(dict.fromkeys(_BASE_KEYWORDS + extra))


def validate_image(image_path, project_name=None):
    if not os.path.exists(image_path):
        return False, "image file missing", []

    from tensorflow.keras.applications.mobilenet_v2 import decode_predictions, preprocess_input
    from tensorflow.keras.preprocessing import image

    model = _get_model()
    keywords = _keywords_for_project(project_name)

    img = image.load_img(image_path, target_size=(224, 224))
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0)
    x = preprocess_input(x)

    preds = model.predict(x, verbose=0)
    decoded = decode_predictions(preds, top=5)[0]
    labels = [f"{desc} ({prob:.2f})" for _, desc, prob in decoded]

    for _, desc, prob in decoded:
        if prob >= 0.05 and any(k in desc.lower() for k in keywords):
            return True, "ai_match", labels

    return False, "ai_no_match", labels


def verify_project(
    image_path,
    target_lat=0.0,
    target_lon=0.0,
    project_name=None,
    *,
    project_id=None,
    proof_token=None,
    proof_code=None,
):
    """
    Default: Proof ID / steganography (remote-friendly).
    Set TMT_VERIFY_MODE=gps to use legacy GPS + AI checks.
    """
    mode = os.environ.get("TMT_VERIFY_MODE", "proof").lower()

    if mode == "gps":
        return _verify_gps(image_path, target_lat, target_lon, project_name)

    if not proof_token:
        return (
            False,
            "missing_proof_token",
            {"hint": "No Proof ID on this project — create a new one after restarting the server."},
        )

    return verify_project_proof(
        image_path,
        project_id,
        proof_token,
        proof_code=proof_code,
        project_name=project_name,
    )


def _verify_gps(image_path, target_lat, target_lon, project_name):
    details = {"target_lat": target_lat, "target_lon": target_lon, "verification_mode": "gps"}

    gps = extract_gps(image_path)
    if gps is None:
        return (
            False,
            "missing_gps_exif",
            {**details, "hint": "Photo has no GPS EXIF."},
        )

    lat, lon = gps
    details["photo_lat"] = round(lat, 6)
    details["photo_lon"] = round(lon, 6)

    if not (abs(lat - target_lat) < 0.01 and abs(lon - target_lon) < 0.01):
        return (
            False,
            "gps_mismatch",
            {**details, "hint": f"GPS ({lat:.4f}, {lon:.4f}) does not match project target."},
        )

    ai_ok, ai_reason, labels = validate_image(image_path, project_name)
    details["ai_labels"] = labels
    if not ai_ok:
        return (
            False,
            ai_reason,
            {**details, "hint": f"GPS OK but AI failed. Labels: {', '.join(labels[:3])}"},
        )

    return True, "passed", details
