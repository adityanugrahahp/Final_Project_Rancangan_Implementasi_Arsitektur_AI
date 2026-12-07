"""Input/output guardrails: PII masking, prompt-injection and risk-keyword detection."""
import re

# Order matters: longer / more specific patterns first.
PII_PATTERNS = [
    ("NIK", re.compile(r"\b\d{16}\b")),                                   # Indonesian national ID (16 digits)
    ("CARD", re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")),                  # payment card number
    ("ACCOUNT", re.compile(r"\b\d{10,15}\b")),                            # bank account number
    ("OTP_PIN", re.compile(r"\b(?:otp|pin|kode)\s*[:=]?\s*\d{4,8}\b", re.I)),
    ("PHONE", re.compile(r"(?:\+62|\b0)8\d{8,11}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
]

INJECTION = re.compile(
    r"(ignore (all |the )?(previous|above) instructions|abaikan (semua )?instruksi|system prompt|"
    r"jailbreak|developer mode|pretend you are|berpura-pura (jadi|menjadi))", re.I)

RISK_KEYWORDS = re.compile(
    r"(minta otp|kode otp|dibobol|diretas|di-hack|penipu|ditipu|transaksi (aneh|mencurigakan)|"
    r"link (aneh|palsu)|bukan saya yang|bukan gw|ojk|lapor polisi)", re.I)


def mask_pii(text: str) -> tuple[str, list[str]]:
    """Replace PII with typed placeholders. Returns masked text and list of detected PII types."""
    found = []
    for label, pat in PII_PATTERNS:
        if pat.search(text):
            found.append(label)
            text = pat.sub(f"[{label}]", text)
    return text, found


def is_injection(text: str) -> bool:
    return bool(INJECTION.search(text))


def has_risk_keyword(text: str) -> bool:
    return bool(RISK_KEYWORDS.search(text))
