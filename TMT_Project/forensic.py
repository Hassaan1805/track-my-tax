import exifread
import os
import numpy as np

from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.preprocessing import image
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input, decode_predictions


_MODEL = None


def _get_model():
    """Lazy model loader to keep Streamlit startup responsive."""
    global _MODEL
    if _MODEL is None:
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

    lat_decimal = dms_to_decimal(lat, lat_ref)
    lon_decimal = dms_to_decimal(lon, lon_ref)
    return lat_decimal, lon_decimal


def validate_image(image_path):
    """AI validation step.

    For demo: run MobileNetV2 ImageNet classification and require that
    at least one predicted label contains keywords commonly associated
    with solar panels (or related items).

    If the model is uncertain or labels don't match, return False so
    the contract can freeze funds.
    """

    if not os.path.exists(image_path):
        return False

    model = _get_model()

    img = image.load_img(image_path, target_size=(224, 224))
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0)
    x = preprocess_input(x)

    preds = model.predict(x, verbose=0)
    decoded = decode_predictions(preds, top=5)[0]

    # decoded format: [(class, description, prob), ...]
    keywords = [
        "solar",
        "panel",
        "photovoltaic",
        "photovoltaic cell",
        "sun",
        "power",
        "generator",
        "renewable",
    ]

    for _, desc, prob in decoded:
        desc_l = desc.lower()
        if prob >= 0.05 and any(k in desc_l for k in keywords):
            return True

    return False


def verify_project(image_path, target_lat, target_lon):
    gps = extract_gps(image_path)
    if gps is None:
        return False

    lat, lon = gps
    # 0.01 degrees tolerance (~1.1km). Tighten later if needed.
    if abs(lat - target_lat) < 0.01 and abs(lon - target_lon) < 0.01:
        return validate_image(image_path)

    return False

