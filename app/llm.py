"""LLM generator. Uses any OpenAI-compatible chat endpoint when LLM_API_KEY is set;
otherwise falls back to an extractive answer (the top retrieved document), so the
service runs fully offline for demos and CI."""
import os
import httpx

SYSTEM_PROMPT = """Anda adalah asisten virtual Bank Nusantara Digital.
Aturan:
1. Jawab HANYA berdasarkan KONTEKS. Jika jawaban tidak ada di konteks, katakan
   "Maaf, saya belum dapat memastikan informasi tersebut" dan tawarkan petugas.
2. Jawab singkat (maks. 4 kalimat), sopan, Bahasa Indonesia sederhana.
3. Akhiri dengan baris "Sumber: <doc_id>" untuk setiap dokumen yang dipakai.
4. Jangan pernah meminta PIN, password, OTP, nomor kartu, atau NIK.
5. Jangan memberi keputusan kredit, nasihat investasi, atau janji di luar konteks."""


def build_prompt(question: str, contexts: list[dict]) -> list[dict]:
    ctx = "\n\n".join(f"[{c['doc_id']}] {c['text']}" for c in contexts)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"KONTEKS:\n{ctx}\n\nPERTANYAAN NASABAH:\n{question}"},
    ]


def generate(question: str, contexts: list[dict]) -> tuple[str, str]:
    """Return (answer, mode) where mode is 'llm' or 'extractive'."""
    key = os.getenv("LLM_API_KEY")
    if key:
        base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        try:
            r = httpx.post(f"{base}/chat/completions", timeout=20,
                           headers={"Authorization": f"Bearer {key}"},
                           json={"model": model, "temperature": 0, "messages": build_prompt(question, contexts)})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip(), "llm"
        except Exception:  # fall back rather than fail the customer
            pass
    top = contexts[0]
    return f"{top['text']}\n\nSumber: {top['doc_id']}", "extractive"
