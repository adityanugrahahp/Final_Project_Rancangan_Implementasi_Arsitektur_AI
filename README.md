# Final_Project_Rancangan_Implementasi_Arsitektur_AI

PoC asisten virtual nasabah berbasis **LLM + Retrieval-Augmented Generation (RAG)** untuk contact center perbankan.
Proyek Akhir **BBK6CAB3 Sistem Kecerdasan Buatan**, kelas BS2SI-50-BLD-02-GJL, Telkom University.

> ⚠️ Bank Nusantara Digital (Bank ND) adalah bank **fiktif**. Seluruh data (utterance, basis pengetahuan, tarif) **sintetis**; tidak ada data nasabah riil.

![CI](../../actions/workflows/ci.yml/badge.svg)

## Arsitektur singkat

```mermaid
flowchart LR
    U[Nasabah] --> API[FastAPI /chat]
    API --> G[Guardrails<br/>PII masking · injection · risk keywords]
    G --> IC[Intent classifier<br/>TF-IDF word+char + LR]
    IC -->|eskalasi / conf < 0.3| H[Handoff ke agen]
    IC -->|in-scope| R[Hybrid retrieval<br/>BM25 + char TF-IDF + intent prior]
    R --> L[LLM generator<br/>atau mode extractive]
    L --> U
```

## Struktur repositori

```
app/            FastAPI service (main.py, engine.py, guardrails.py, llm.py)
poc/            Eksperimen: make_data.py, experiment.py, roi.py, results.json, figures
poc/data/       Data sintetis: intents.csv (1.500 utterance, 15 intent), kb.json (18 dokumen)
tests/          Unit test + quality gate (dijalankan di CI)
.github/        GitHub Actions: reproduksi eksperimen → test → build & smoke-test Docker
Dockerfile      Image produksi-ringan (python:3.11-slim, non-root)
```

## Menjalankan secara lokal

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
# buka http://localhost:8000/docs untuk Swagger UI
```

Contoh:
```bash
curl -X POST localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"message":"admin tabungan ND Plus sebulan brp?"}'
```

**Mode LLM (opsional):** salin `.env.example` → `.env`, isi `LLM_API_KEY` (endpoint OpenAI-compatible apa pun), lalu `export $(cat .env | xargs)`.
Tanpa key, layanan berjalan dalam **mode extractive** (mengembalikan dokumen KB teratas + sumber), cukup untuk demo dan CI.
**Jangan pernah commit `.env`.**

## Reproduksi hasil eksperimen

```bash
cd poc
python make_data.py     # data sintetis (seed 42)
python experiment.py    # tabel hasil → results.json + fig_*.png
python roi.py           # business case (NPV, ROI, payback)
cd .. && pytest -q      # 9 test termasuk quality gate
```

### Hasil utama (test set template-disjoint, 395 query)

| Komponen | Metrik | Hasil |
|---|---|---|
| Intent classifier (Logistic Regression) | Macro-F1 | 0,773 |
| Retrieval (Hybrid + intent prior) | Recall@3 / MRR | 0,904 / 0,790 |
| Eskalasi (τ = 0,3) | Recall / Precision | 1,000 / 0,816 |
| Fairness (gap accuracy antar-register) | pp | 11,1 (perlu mitigasi) |
| Latency in-process (500 request) | p95 | ±2,6 ms (tanpa LLM) |

## Deploy staging

Staging berjalan di **GitHub Codespaces** (gratis, tanpa kartu kredit):

1. Code → Codespaces → Create codespace on main
2. `pip install -r requirements.txt`
3. `python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
4. Tab **Ports** → port 8000 → Port Visibility: **Public** → buka `<forwarded-url>/docs`

Image Docker (`Dockerfile`) dibangun dan diuji otomatis oleh GitHub Actions, sehingga siap dipindah ke platform kontainer mana pun (Railway, Hugging Face Spaces, VM kampus).

## Endpoint

| Method | Path | Fungsi |
|---|---|---|
| POST | `/chat` | Menjawab pertanyaan / eskalasi; selalu menyertakan disclosure AI, intent, confidence, sumber |
| GET | `/health` | Health check |
| GET | `/metrics` | Jumlah request, eskalasi, PII masked, injection diblokir, latency p95 |

## Tata kelola

- Disclosure AI di setiap respons (EU AI Act Pasal 50).
- PII masking sebelum teks diproses (UU PDP No. 27/2022); PII tidak pernah dikembalikan dalam jawaban.
- Kebijakan eskalasi human-in-the-loop (E1 minta agen, E2 risiko/fraud, E4 confidence rendah, E7 injection).
- Model card & risk register: lihat dokumen proyek.

## Lisensi & sitasi

Kode: MIT. Data sintetis: CC BY 4.0.
Kontributor (CRediT): _isi nama anggota A/B/C di sini_.
