"""
parser.py - Parses two types of spending inputs:
1. Nigerian bank debit SMS alerts (GTBank, Access, Zenith, UBA, etc.)
2. Manual entries typed by the user (e.g., "500 food", "spent 1200 transport")
"""

import re

# Keywords used to auto-categorize spending
CATEGORIES = {
    "food":      ["food", "eat", "restaurant", "lunch", "dinner", "breakfast",
                  "rice", "chicken", "suya", "jollof", "puff puff", "buka",
                  "eatery", "shoprite", "spar", "domino", "kfc", "chicken republic",
                  "coldstone", "cake", "snack", "drink"],
    "transport": ["transport", "danfo", "keke", "uber", "bolt", "bus", "taxi",
                  "okada", "fuel", "petrol", "filling station", "total", "ardova",
                  "nnpc", "ride", "travel", "flight", "park"],
    "data":      ["data", "internet", "mtn", "glo", "airtel", "9mobile",
                  "etisalat", "smile", "spectranet"],
    "recharge":  ["recharge", "airtime", "call credit", "vtu", "topup"],
    "bills":     ["bills", "electricity", "nepa", "phcn", "disco", "water",
                  "rent", "cable", "dstv", "gotv", "startimes", "netflix",
                  "subscription", "waste"],
    "shopping":  ["shopping", "market", "bought", "purchase", "clothes", "shoes",
                  "amazon", "jumia", "konga", "bag", "fashion", "fabric"],
    "health":    ["hospital", "pharmacy", "medicine", "drugs", "doctor",
                  "clinic", "lab", "test", "health"],
    "savings":   ["save", "savings", "piggybank", "piggyves", "cowrywise",
                  "invest", "wallet", "transfer to savings"],
    "business":  ["business", "supplies", "printing", "delivery", "logistics"],
}

# Regex patterns for Nigerian bank debit SMS alerts
BANK_PATTERNS = [
    # GTBank: "Acct: ...  Debit: NGN5,000.00"
    r"(?i)debit[:\s]+(?:ngn|₦|n)?\s*([\d,]+\.?\d*)",
    # Access: "Your account was debited NGN 2,500"
    r"(?i)(?:account|acct).*?debited.*?(?:ngn|₦|n)\s*([\d,]+\.?\d*)",
    # UBA / First Bank: "A debit of NGN500.00"
    r"(?i)(?:a debit of|debited with|charged)\s*(?:ngn|₦|n)\s*([\d,]+\.?\d*)",
    # Zenith: "You have been debited ₦5,000"
    r"(?i)(?:you have been debited|amount debited)\s*(?:ngn|₦|n)?\s*([\d,]+\.?\d*)",
    # Generic NGN amount + debit keyword nearby
    r"(?i)(?:ngn|₦)\s*([\d,]+\.?\d*).*?(?:debit|withdrawn|sent|transfer)",
    r"(?i)(?:debit|withdrawn|sent|transfer).*?(?:ngn|₦)\s*([\d,]+\.?\d*)",
]

BANK_KEYWORDS = [
    "debit", "debited", "credit", "account", "acct", "balance", "ngn",
    "naira", "gtb", "gtbank", "access bank", "zenith", "uba", "first bank",
    "sterling", "wema", "keystone", "fidelity", "stanbic", "ecobank",
    "polaris", "union bank", "transaction", "transfer"
]


def parse_bank_alert(text: str) -> dict | None:
    """
    Detects and parses Nigerian bank SMS debit alerts.
    Returns a dict with amount, category, description, source — or None.
    """
    text_lower = text.lower()

    # Quick check: does this look like a bank alert?
    is_bank_alert = any(kw in text_lower for kw in BANK_KEYWORDS)
    if not is_bank_alert:
        return None

    # Try each regex pattern
    for pattern in BANK_PATTERNS:
        match = re.search(pattern, text)
        if match:
            try:
                amount = float(match.group(1).replace(",", ""))
                if amount <= 0:
                    continue

                description = _extract_merchant(text) or "Bank debit"
                category = _categorize(description + " " + text)

                return {
                    "amount": amount,
                    "category": category,
                    "description": description,
                    "source": "bank_alert"
                }
            except (ValueError, IndexError):
                continue

    return None


def parse_manual_entry(text: str) -> dict | None:
    """
    Parses manual spending entries typed by the user.
    Supports formats like:
      - "500 food"
      - "spent 1200 transport"
      - "danfo 150"
      - "recharge 200"
    Returns a dict or None.
    """
    text = text.lower().strip()

    # Remove leading trigger words
    text = re.sub(r"^(spent|spend|paid|pay|bought|buy|used|use|send)\s+", "", text)

    # Pattern A: "500 food" or "1,200 transport"
    match = re.match(r"^([\d,]+\.?\d*)\s+(.+)$", text)
    if match:
        return _build_manual(match.group(1), match.group(2))

    # Pattern B: "food 500" or "transport 1200"
    match = re.match(r"^(.+?)\s+([\d,]+\.?\d*)$", text)
    if match:
        return _build_manual(match.group(2), match.group(1))

    return None


# ---- Helpers ---- #

def _build_manual(amount_str: str, description: str) -> dict | None:
    try:
        amount = float(amount_str.replace(",", ""))
        if amount <= 0:
            return None
        description = description.strip()
        return {
            "amount": amount,
            "category": _categorize(description),
            "description": description,
            "source": "manual"
        }
    except ValueError:
        return None


def _categorize(text: str) -> str:
    """Match text against known category keywords."""
    text = text.lower()
    for category, keywords in CATEGORIES.items():
        if any(kw in text for kw in keywords):
            return category
    return "other"


def _extract_merchant(text: str) -> str | None:
    """Try to pull merchant/recipient name from bank SMS text."""
    patterns = [
        r"(?:at|to|from|merchant[:\s]+)\s*([A-Z][A-Z0-9\s&]{2,30}?)(?:\s+on\b|\s+\d|\s*,|$)",
        r"(?:description[:\s]+)([A-Za-z0-9\s]{3,30}?)(?:\s+on\b|\s*ref|\s*,|$)",
        r"(?:trfto|transfer to)\s*([A-Za-z\s]{3,30}?)(?:\s*\||\s*ref|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            result = match.group(1).strip()
            if len(result) > 2:
                return result.title()
    return None
