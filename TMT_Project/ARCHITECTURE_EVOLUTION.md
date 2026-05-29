# Track-My-Tax (TMT) — Production-Grade Academic/Demo Evolution

This document upgrades the current Streamlit+Solidity demo into a production-ready academic/demo architecture **without losing simplicity**.

---

## 1) Keep the core innovation (what already works)
The current system avoids “blockchain-for-the-sake-of-blockchain” and follows a clean accountability heartbeat:

**Citizen trust → Transparent allocation → Verification → Controlled release**

That triangle should remain unchanged.

---

## 2) Recommended High-Level Architecture (FastAPI + React)

### Components
- **React Frontend** (Citizen UI + Admin UI)
- **FastAPI Backend** (business logic + rule engine + verification orchestration)
- **MySQL** (projects, allocations, transactions, votes, proofs, verification results)
- **File storage** (uploaded proof images)
- **AI Verification service** (OpenCV/YOLO or lightweight models)
- **Blockchain simulator or Ganache integration** (optional for the demo path)

### Dataflow
1. User logs in / selects project
2. Payment is simulated (demo mode)
3. Credits are allocated and escrow locked (contract state)
4. Admin/contract triggers verification pipeline
5. Result stored in DB and reflected on the UI + blockchain state
6. If approved → `releaseFunds()`

---

## 3) Suggested Professional Folder Structure

### Frontend (React)
```text
frontend/
├── public/
├── src/
│   ├── api/
│   │   ├── auth.js
│   │   ├── projects.js
│   │   ├── votes.js
│   │   └── transactions.js
│   ├── components/
│   │   ├── Navbar.jsx
│   │   ├── Sidebar.jsx
│   │   ├── ProjectCard.jsx
│   │   ├── VotePanel.jsx
│   │   ├── ProgressTracker.jsx
│   │   └── TransparencyChart.jsx
│   ├── pages/
│   │   ├── Dashboard.jsx
│   │   ├── Projects.jsx
│   │   ├── ProjectDetails.jsx
│   │   ├── AdminPanel.jsx
│   │   ├── OrganizerPanel.jsx
│   │   └── Transparency.jsx
│   ├── context/
│   │   └── AuthContext.jsx
│   ├── hooks/
│   ├── styles/
│   └── App.jsx
└── package.json
```

### Backend (FastAPI)
```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── auth_routes.py
│   │   ├── project_routes.py
│   │   ├── vote_routes.py
│   │   ├── proof_routes.py
│   │   ├── transaction_routes.py
│   │   └── verification_routes.py
│   ├── core/
│   │   ├── security.py
│   │   ├── config.py
│   │   ├── database.py
│   │   └── dependencies.py
│   ├── models/
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── allocation.py
│   │   ├── transaction.py
│   │   ├── proof.py
│   │   └── verification.py
│   ├── schemas/
│   │   ├── user_schema.py
│   │   ├── project_schema.py
│   │   └── proof_schema.py
│   ├── services/
│   │   ├── allocation_service.py
│   │   ├── escrow_service.py
│   │   ├── verification_service.py
│   │   ├── ai_detection_service.py
│   │   ├── metadata_service.py
│   │   └── audit_service.py
│   └── ai/
│       ├── yolo_detector.py
│       ├── metadata_checker.py
│       └── tamper_detection.py
├── uploads/
├── requirements.txt
├── .env
└── Dockerfile
```

---

## 4) Recommended Database Schema (MySQL)

### Users
```sql
Users(
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(255),
    email VARCHAR(255) UNIQUE,
    password_hash VARCHAR(255),
    role ENUM('citizen','organizer','admin'),
    credit_balance DECIMAL(10,2),
    trust_score INT DEFAULT 50,
    created_at TIMESTAMP
)
```

### Projects
```sql
Projects(
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(255),
    description TEXT,
    budget DECIMAL(10,2),
    allocated_funds DECIMAL(10,2),
    location VARCHAR(255),
    status ENUM(
        'pending','in_progress','completed','under_review'
    ),
    organizer_id INT,
    created_at TIMESTAMP
)
```

### Allocations
```sql
Allocations(
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    project_id INT,
    credits_allocated DECIMAL(10,2),
    created_at TIMESTAMP
)
```

### Transactions
```sql
Transactions(
    id INT PRIMARY KEY AUTO_INCREMENT,
    sender_id INT,
    receiver_id INT,
    amount DECIMAL(10,2),
    type VARCHAR(100),
    immutable_hash VARCHAR(255),
    timestamp TIMESTAMP
)
```

### Proofs
```sql
Proofs(
    id INT PRIMARY KEY AUTO_INCREMENT,
    project_id INT,
    file_path VARCHAR(255),
    gps_data VARCHAR(255),
    uploaded_at TIMESTAMP,
    metadata_status VARCHAR(100)
)
```

### Verification Results
```sql
VerificationResults(
    id INT PRIMARY KEY AUTO_INCREMENT,
    proof_id INT,
    ai_result VARCHAR(100),
    metadata_result VARCHAR(100),
    dispute_rate FLOAT,
    final_decision ENUM('approved','rejected','under_review'),
    reviewed_at TIMESTAMP
)
```

---

## 5) High-Value Production Upgrades

### (A) Trust Score for Organizers
- Successful completions increase trust.
- Disputes/rejections decrease trust.

### (B) Community Dispute Mechanism
- Citizens flag suspicious proofs.
- If dispute_rate exceeds threshold → auto audit.

### (C) Escrow Locking System
- Credits allocated → escrow locked.
- Funds released only after approval.

---

## 6) Better Verification Logic (Weighted Scoring)
Replace binary pass/fail with interpretable scoring:

```text
score = 0

metadata_valid -> score += 40
object_detected -> score += 40
organizer_trust > 80 -> score += 10
dispute_rate < 10 -> score += 10

score >= 75 -> approve()
50 <= score < 75 -> review()
score < 50 -> reject()
```

This increases explainability for academic evaluation.

---

## 7) Killer Demo Features (Low Effort, High Impact)
- **Live Transparency Map**: show project/funding/verification/proofs.
- **Public Audit Timeline**: like GitHub commits but for civic spending.

---

## 8) Essential Security Features
- Password hashing (bcrypt)
- JWT authentication/expiry
- File upload validation
- Rate limiting
- Role-based access control
- SQL transaction rollback for escrow consistency

---

## 9) MVP Scope (Avoid Scope Creep)
- Phase 1: Auth, projects, allocation, escrow simulation, proof upload, simple verification, dashboard
- Phase 2: maps, disputes, reputation, analytics
- Phase 3: real blockchain + mobile + government integrations

---

## 10) Final framing for thesis/FYP
**“An AI-assisted transparent civic micro-funding framework using citizen-driven allocation and automated verification.”**

---

## Conclusion
Keep your current triangle—**Citizen Participation + Transparent Escrow + Verification Pipeline**—and upgrade surrounding infrastructure (API + DB + audits) for production-grade research credibility.

