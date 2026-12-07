# Risk Register — Bank ND Virtual Assistant (PoC)

Skala Likelihood (L) dan Impact (I) 1–5; skor = L × I.

| ID | Risiko | Kategori | L | I | Skor | Mitigasi | Pemilik | Residual (L×I) |
|---|---|---|---|---|---|---|---|---|
| R1 | **Halusinasi**: jawaban biaya/prosedur salah → kerugian nasabah & komplain | Model / Konsumen | 4 | 5 | **20** | RAG + sitasi wajib, validator faithfulness, jawab "tidak tahu" bila tidak ada sumber, golden set regression test di CI | B | 2×5 = 10 |
| R2 | **Kebocoran PII** ke LLM eksternal / log | Privasi / Hukum | 3 | 5 | **15** | Masking 2 lapis, uji PII 100%, pseudonim, retensi 90 hari, DPA vendor | C | 1×5 = 5 |
| R3 | **Prompt injection / jailbreak** (mis. memaksa bot memberi info internal atau berkata kasar) | Keamanan | 4 | 4 | **16** | Guardrail input/output, isolasi system prompt, tool-call read-only, red-team 100 skenario | C | 2×4 = 8 |
| R4 | **Konten KB usang** (biaya/promo berubah) | Data / Operasional | 4 | 4 | **16** | Pemilik konten per dokumen, metadata tanggal berlaku, re-index otomatis, peringatan dokumen > 90 hari | A (BU) | 2×4 = 8 |
| R5 | **Bias kualitas layanan** terhadap kelompok rentan/dialek | Etika / Fairness | 3 | 4 | **12** | Audit fairness (3.2), augmentasi data, eskalasi proaktif | B | 2×3 = 6 |
| R6 | **Over-automation / deflection semu**: nasabah terjebak bot, lalu menelepon juga | Bisnis / CX | 3 | 4 | **12** | Tombol agen selalu ada, KPI resolusi (bukan containment saja), monitoring repeat contact | A | 2×3 = 6 |
| R7 | **Ketergantungan vendor & biaya token** melonjak | Strategis / Finansial | 3 | 3 | **9** | Arsitektur model-agnostic, caching jawaban FAQ, opsi open-weight, alert biaya | C | 2×3 = 6 |
| R8 | **Non-kepatuhan regulasi** (PDP, OJK, disclosure AI) | Hukum / Reputasi | 2 | 5 | **10** | DPIA, checklist kepatuhan, review DPO sebelum go-live, audit log | C | 1×5 = 5 |
