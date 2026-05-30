from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from solcx import compile_source, set_solc_version
from web3 import Web3
from werkzeug.utils import secure_filename

from forensic import verify_project
from proof import create_marker_png, embed_proof_in_image, generate_proof_token

import io
import json
import os
import random
from datetime import datetime, timedelta, timezone

import numpy as np

try:
    from sklearn.ensemble import RandomForestClassifier

    _SKLEARN_AVAILABLE = True
except ImportError:
    _SKLEARN_AVAILABLE = False

APP_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(APP_DIR, "uploads")
PROJECTS_PATH = os.path.join(APP_DIR, "projects.json")

app = Flask(__name__, static_folder=APP_DIR, static_url_path="")
CORS(app)

def _default_projects():
    return [
        {
            "id": 1,
            "name": "Install Solar Panels in Lab 4",
            "budget": 1000,
            "target_lat": 34.0151,
            "target_lon": 71.5249,
            "created_at": (datetime.now(timezone.utc) - timedelta(days=12)).isoformat(),
            "tx_count": 2,
        },
        {
            "id": 2,
            "name": "Upgrade Network Infrastructure",
            "budget": 1500,
            "target_lat": 34.0151,
            "target_lon": 71.5249,
            "created_at": (datetime.now(timezone.utc) - timedelta(days=7)).isoformat(),
            "tx_count": 1,
        },
        {
            "id": 3,
            "name": "Community Health Hub",
            "budget": 1800,
            "target_lat": 34.0151,
            "target_lon": 71.5249,
            "created_at": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
            "tx_count": 0,
        },
    ]


def _load_projects():
    if not os.path.exists(PROJECTS_PATH):
        return _default_projects()
    try:
        with open(PROJECTS_PATH, "r") as f:
            data = json.load(f)
        if isinstance(data, list) and data:
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return _default_projects()


def _save_projects():
    with open(PROJECTS_PATH, "w") as f:
        json.dump(PROJECTS, f, indent=2)


PROJECTS = _load_projects()


def _ensure_proof_token(meta):
    if not meta.get("proof_token"):
        meta["proof_token"] = generate_proof_token()
    return meta["proof_token"]


def _migrate_projects_proof_tokens():
    changed = False
    for meta in PROJECTS:
        if not meta.get("proof_token"):
            _ensure_proof_token(meta)
            changed = True
    if changed:
        _save_projects()


_migrate_projects_proof_tokens()


class AppError(Exception):
    pass


def _get_contract():
    contract_path = os.path.join(APP_DIR, "contract_address.txt")
    if not os.path.exists(contract_path):
        raise AppError("Contract not deployed. Run deploy_contract.py first.")

    with open(contract_path, "r") as f:
        contract_address = f.read().strip()

    w3_local = Web3(Web3.HTTPProvider("http://127.0.0.1:8545"))
    if not w3_local.is_connected():
        raise AppError("Ganache not reachable at http://127.0.0.1:8545.")

    set_solc_version("0.8.0")
    with open(os.path.join(APP_DIR, "TMT.sol"), "r") as f:
        source = f.read()

    compiled = compile_source(source)
    contract_interface = compiled["<stdin>:TMT"]
    return w3_local, w3_local.eth.contract(
        address=contract_address, abi=contract_interface["abi"]
    )


w3, contract = _get_contract()

_RISK_MODEL = None


def _risk_label_from_score(score):
    if score >= 0.75:
        return "CRITICAL"
    if score >= 0.55:
        return "HIGH"
    if score >= 0.35:
        return "MEDIUM"
    return "LOW"


def _train_risk_model():
    if not _SKLEARN_AVAILABLE:
        return None

    random.seed(42)
    np.random.seed(42)

    samples = 600
    features = []
    labels = []
    for _ in range(samples):
        velocity = random.random()
        escrow_ratio = random.random()
        tx_norm = random.random()
        age_norm = random.random()
        score = (
            0.35 * velocity
            + 0.3 * escrow_ratio
            + 0.2 * tx_norm
            + 0.15 * age_norm
        )
        label = _risk_label_from_score(score)
        features.append([velocity, escrow_ratio, tx_norm, age_norm])
        labels.append(label)

    model = RandomForestClassifier(
        n_estimators=120,
        max_depth=6,
        random_state=42,
    )
    model.fit(np.array(features), np.array(labels))
    return model


def _project_features(meta, budget, escrow):
    meta = _ensure_project_meta(meta)
    created_at = meta.get("created_at")
    try:
        created_dt = datetime.fromisoformat(created_at)
    except (TypeError, ValueError):
        created_dt = datetime.now(timezone.utc)

    age_days = max((datetime.now(timezone.utc) - created_dt).days, 0)
    escrow_ratio = min(escrow / budget, 1.0) if budget else 0.0
    velocity = (escrow_ratio / max(age_days, 1)) * 30
    velocity = min(velocity, 1.0)
    activity_boost = int(escrow_ratio * 10)
    effective_tx = meta.get("tx_count", 0) + activity_boost
    tx_norm = min(effective_tx / 20, 1.0)
    age_norm = min(age_days / 90, 1.0)
    return [velocity, escrow_ratio, tx_norm, age_norm]


def _ensure_project_meta(meta):
    if not meta.get("created_at"):
        meta["created_at"] = (
            datetime.now(timezone.utc) - timedelta(days=meta.get("id", 1) * 5)
        ).isoformat()
    if "tx_count" not in meta:
        meta["tx_count"] = meta.get("id", 0)
    return meta


def _predict_risk(meta, budget, escrow):
    features = _project_features(meta, budget, escrow)
    if _RISK_MODEL:
        probs = _RISK_MODEL.predict_proba([features])[0]
        labels = _RISK_MODEL.classes_.tolist()
        scores = {label: round(prob * 100, 1) for label, prob in zip(labels, probs)}
        best_label = max(scores, key=scores.get)
        return best_label, scores, scores.get(best_label, 0)

    score = (
        0.35 * features[0]
        + 0.3 * features[1]
        + 0.2 * features[2]
        + 0.15 * features[3]
    )
    label = _risk_label_from_score(score)
    confidence = round((0.55 + 0.45 * score) * 100, 1)
    return label, {label: confidence}, confidence


_RISK_MODEL = _train_risk_model()


def _project_state(project_id):
    budget, escrow, verified, frozen, contractor = contract.functions.getProject(
        project_id
    ).call()
    meta = next(p for p in PROJECTS if p["id"] == project_id)
    _ensure_project_meta(meta)
    risk_label, risk_scores, confidence = _predict_risk(meta, budget, escrow)
    return {
        "id": project_id,
        "name": meta["name"],
        "budget": budget,
        "escrow": escrow,
        "verified": verified,
        "frozen": frozen,
        "contractor": contractor,
        "proof_token": _ensure_proof_token(meta),
        "target_lat": meta.get("target_lat"),
        "target_lon": meta.get("target_lon"),
        "risk": risk_label,
        "risk_scores": risk_scores,
        "risk_confidence": confidence,
    }


@app.route("/")
def index():
    return send_from_directory(APP_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/projects")
def api_projects():
    return jsonify({"projects": [_project_state(p["id"]) for p in PROJECTS]})


@app.route("/api/projects/create", methods=["POST"])
def api_create_project():
    payload = request.get_json(silent=True) or {}
    name = payload.get("name")
    budget = payload.get("budget")
    contractor = payload.get("contractor")
    target_lat = payload.get("target_lat", 34.0151)
    target_lon = payload.get("target_lon", 71.5249)

    if not name:
        return jsonify({"error": "name is required"}), 400
    if budget is None:
        return jsonify({"error": "budget is required"}), 400
    if not contractor:
        return jsonify({"error": "contractor is required"}), 400

    try:
        target_lat = float(target_lat)
        target_lon = float(target_lon)
    except (TypeError, ValueError):
        return jsonify({"error": "target_lat and target_lon must be numbers"}), 400

    if not (-90 <= target_lat <= 90) or not (-180 <= target_lon <= 180):
        return jsonify({"error": "latitude must be -90..90 and longitude -180..180"}), 400

    if abs(target_lat) < 0.001 and abs(target_lon) > 1:
        return jsonify(
            {
                "error": "latitude looks missing (0). Use e.g. 34.0151 for lat and 71.5249 for lon."
            }
        ), 400

    # Common mistake: longitude entered as latitude (e.g. 71.x in lat field).
    if abs(target_lat) > 50 and abs(target_lon) < 50:
        target_lat, target_lon = target_lon, target_lat

    admin_addr = w3.eth.accounts[0]
    tx = contract.functions.createProject(contractor, int(budget)).transact(
        {"from": admin_addr}
    )
    w3.eth.wait_for_transaction_receipt(tx)
    new_id = contract.functions.projectCount().call()

    proof_token = generate_proof_token()
    PROJECTS.append(
        {
            "id": new_id,
            "name": name,
            "budget": int(budget),
            "target_lat": float(target_lat),
            "target_lon": float(target_lon),
            "proof_token": proof_token,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "tx_count": 0,
        }
    )
    _save_projects()

    return jsonify({"project": _project_state(new_id)})


@app.route("/embed-proof.html")
def embed_proof_page():
    return send_from_directory(APP_DIR, "embed-proof.html")


@app.route("/api/embed-proof", methods=["POST"])
def api_embed_proof():
    project_id = request.form.get("project_id")
    upload = request.files.get("file")
    if not project_id:
        return jsonify({"error": "project_id is required"}), 400
    if not upload:
        return jsonify({"error": "file is required"}), 400

    project_id = int(project_id)
    meta = next((p for p in PROJECTS if p["id"] == project_id), None)
    if not meta:
        return jsonify({"error": "project not found"}), 404

    token = _ensure_proof_token(meta)
    _save_projects()

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = secure_filename(upload.filename or f"embed_{project_id}.jpg")
    temp_path = os.path.join(UPLOAD_DIR, f"temp_{filename}")
    upload.save(temp_path)

    try:
        png_bytes = embed_proof_in_image(
            temp_path,
            project_id,
            token,
            project_name=meta.get("name"),
        )
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as err:
        return jsonify({"error": f"Embed error: {err}"}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return send_file(
        io.BytesIO(png_bytes),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"tmt-proof-project-{project_id}.png",
    )


@app.route("/api/projects/<int:project_id>/marker.png")
def api_project_marker(project_id):
    meta = next((p for p in PROJECTS if p["id"] == project_id), None)
    if not meta:
        return jsonify({"error": "project not found"}), 404
    token = _ensure_proof_token(meta)
    _save_projects()
    png = create_marker_png(project_id, token)
    return send_file(
        io.BytesIO(png),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"tmt-proof-marker-{project_id}.png",
    )


@app.route("/api/projects/delete", methods=["POST"])
def api_delete_project():
    payload = request.get_json(silent=True) or {}
    project_id = payload.get("project_id")
    if not project_id:
        return jsonify({"error": "project_id is required"}), 400

    project_id = int(project_id)
    global PROJECTS
    if not any(p["id"] == project_id for p in PROJECTS):
        return jsonify({"error": "project not found"}), 404

    PROJECTS = [p for p in PROJECTS if p["id"] != project_id]
    _save_projects()
    return jsonify({"deleted": project_id})


@app.route("/api/balance", methods=["POST"])
def api_balance():
    payload = request.get_json(silent=True) or {}
    address = payload.get("address")
    if not address:
        return jsonify({"error": "wallet address is required"}), 400

    balance = contract.functions.getCreditBalance(address).call()
    return jsonify({"balance": balance})


@app.route("/api/mint", methods=["POST"])
def api_mint():
    payload = request.get_json(silent=True) or {}
    address = payload.get("address")
    amount = payload.get("amount")
    if not address:
        return jsonify({"error": "wallet address is required"}), 400
    if amount is None:
        return jsonify({"error": "amount is required"}), 400

    tx = contract.functions.mintCredits(int(amount)).transact({"from": address})
    w3.eth.wait_for_transaction_receipt(tx)
    balance = contract.functions.getCreditBalance(address).call()
    return jsonify({"balance": balance})


@app.route("/api/allocate", methods=["POST"])
def api_allocate():
    payload = request.get_json(silent=True) or {}
    address = payload.get("address")
    amount = payload.get("amount")
    project_id = payload.get("project_id")

    if not address:
        return jsonify({"error": "wallet address is required"}), 400
    if amount is None:
        return jsonify({"error": "amount is required"}), 400
    if not project_id:
        return jsonify({"error": "project_id is required"}), 400

    balance = contract.functions.getCreditBalance(address).call()
    if balance < int(amount):
        return jsonify({"error": "insufficient credits"}), 400

    tx = contract.functions.allocateCredits(int(project_id), int(amount)).transact(
        {"from": address}
    )
    w3.eth.wait_for_transaction_receipt(tx)
    for meta in PROJECTS:
        if meta["id"] == int(project_id):
            meta["tx_count"] = meta.get("tx_count", 0) + 1
            break
    _save_projects()
    return jsonify({"project": _project_state(int(project_id))})


@app.route("/api/verify", methods=["POST"])
def api_verify():
    project_id = request.form.get("project_id")
    upload = request.files.get("file")
    if not project_id:
        return jsonify({"error": "project_id is required"}), 400
    if not upload:
        return jsonify({"error": "file is required"}), 400

    project_id = int(project_id)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = secure_filename(upload.filename or f"project_{project_id}.jpg")
    image_path = os.path.join(UPLOAD_DIR, filename)
    upload.save(image_path)

    meta = next(p for p in PROJECTS if p["id"] == project_id)
    budget, escrow, verified, frozen, _contractor = contract.functions.getProject(
        project_id
    ).call()
    if frozen:
        return jsonify(
            {
                "error": "Project is already frozen on-chain. Create a new project and redeploy if needed.",
                "forensic_ok": False,
                "reason": "already_frozen",
            }
        ), 400

    proof_code = request.form.get("proof_code")
    forensic_ok, reason, details = verify_project(
        image_path,
        meta.get("target_lat", 0),
        meta.get("target_lon", 0),
        project_name=meta.get("name"),
        project_id=project_id,
        proof_token=meta.get("proof_token"),
        proof_code=proof_code,
    )

    if not forensic_ok:
        # Do not call submitVerificationResult(false) — that permanently freezes on-chain.
        return jsonify(
            {
                "forensic_ok": False,
                "reason": reason,
                "details": details,
                "project": _project_state(project_id),
                "error": details.get("hint", reason),
            }
        ), 400

    admin_addr = w3.eth.accounts[0]
    tx = contract.functions.submitVerificationResult(project_id, True).transact(
        {"from": admin_addr}
    )
    w3.eth.wait_for_transaction_receipt(tx)

    tx2 = contract.functions.releaseFunds(project_id).transact({"from": admin_addr})
    w3.eth.wait_for_transaction_receipt(tx2)

    for meta in PROJECTS:
        if meta["id"] == project_id:
            meta["tx_count"] = meta.get("tx_count", 0) + 1
            break
    _save_projects()

    return jsonify(
        {
            "forensic_ok": True,
            "reason": reason,
            "details": details,
            "project": _project_state(project_id),
        }
    )


@app.route("/<path:filename>")
def static_files(filename):
    # Must be registered after /api/* routes or POST /api/embed-proof returns 405.
    if filename.startswith("api/"):
        return jsonify({"error": "not found"}), 404
    return send_from_directory(APP_DIR, filename)


@app.errorhandler(AppError)
def handle_app_error(err):
    return jsonify({"error": str(err)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
