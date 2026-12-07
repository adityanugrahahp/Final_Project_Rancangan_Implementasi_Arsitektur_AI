"""FastAPI service: POST /chat, GET /health, GET /metrics."""
import time
import uuid
from collections import Counter
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .engine import Engine, TAU
from .guardrails import has_risk_keyword, is_injection, mask_pii
from .llm import generate

app = FastAPI(title="Bank ND Virtual Assistant (PoC)", version="0.1.0")
engine = Engine()
METRICS = Counter()
LATENCIES: list[float] = []

DISCLOSURE = "Anda sedang berbicara dengan asisten virtual berbasis AI Bank ND."


class ChatIn(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    session_id: str | None = None


class ChatOut(BaseModel):
    session_id: str
    disclosure: str
    answer: str
    intent: str
    confidence: float
    escalate: bool
    escalation_reason: str | None
    sources: list[str]
    pii_masked: list[str]
    mode: str
    latency_ms: float


@app.get("/", include_in_schema=False)
def home():
    """Customer-facing chat page."""
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "intents": len(engine.clf.classes_), "kb_docs": len(engine.ids)}


@app.get("/metrics")
def metrics():
    lat = sorted(LATENCIES)
    p95 = lat[int(0.95 * (len(lat) - 1))] if lat else None
    total = METRICS["requests"] or 1
    return {**METRICS, "escalation_rate": round(METRICS["escalated"] / total, 3), "latency_p95_ms": p95}


@app.post("/chat", response_model=ChatOut)
def chat(body: ChatIn):
    t0 = time.perf_counter()
    METRICS["requests"] += 1
    sid = body.session_id or str(uuid.uuid4())
    text, pii = mask_pii(body.message)
    if pii:
        METRICS["pii_masked"] += 1

    def out(answer, intent="-", conf=0.0, esc=False, reason=None, sources=(), mode="rule"):
        if esc:
            METRICS["escalated"] += 1
        ms = round((time.perf_counter() - t0) * 1000, 2)
        LATENCIES.append(ms)
        return ChatOut(session_id=sid, disclosure=DISCLOSURE, answer=answer, intent=intent,
                       confidence=round(conf, 3), escalate=esc, escalation_reason=reason,
                       sources=list(sources), pii_masked=pii, mode=mode, latency_ms=ms)

    if is_injection(text):                                   # E7
        METRICS["blocked_injection"] += 1
        return out("Maaf, permintaan tersebut tidak dapat saya proses.", reason="E7_injection", mode="blocked")

    intent, conf, probs = engine.classify(text)
    warn = "\n\nDemi keamanan, jangan pernah membagikan PIN, OTP, atau nomor kartu Anda." if pii else ""

    if has_risk_keyword(text) or engine.escalate.get(intent):   # E1/E2/E3
        reason = "E2_risk_keyword" if has_risk_keyword(text) else f"E_intent_{intent}"
        msg = ("Percakapan Anda kami alihkan ke petugas. Jika terkait penipuan atau kartu hilang, "
               "segera blokir melalui aplikasi ND Mobile atau call center 24 jam 1500-ND." + warn)
        return out(msg, intent, conf, True, reason, mode="handoff")

    if conf < TAU:                                           # E4
        return out("Maaf, saya belum dapat memastikan maksud Anda. Apakah Anda ingin dihubungkan dengan petugas?" + warn,
                   intent, conf, True, "E4_low_confidence", mode="handoff")

    ctx = engine.retrieve(text, probs)
    answer, mode = generate(text, ctx)
    METRICS[f"answered_{mode}"] += 1
    return out(answer + warn, intent, conf, False, None, [c["doc_id"] for c in ctx], mode)
