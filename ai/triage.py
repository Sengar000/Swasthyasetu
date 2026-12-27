"""Rule-based triage for SwasthyaSetu (DRAFT rules, not doctor-validated).

This module reads clinical keywords from triage_rules.json, understands
English / Hindi / Hinglish text, and returns a safe triage level plus a
read-back summary. Unknown or partly unclear input is never GREEN.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

RULES_PATH = Path(__file__).with_name("triage_rules.json")
RULES = json.loads(RULES_PATH.read_text(encoding="utf-8"))
RULE_STATUS = RULES.get("meta", {}).get("status", "draft")
DOCTOR_VALIDATED = RULES.get("meta", {}).get("doctor_validated", False)

LEVEL_ORDER = {"GREEN": 0, "YELLOW": 1, "RED": 2}


# ---------------------------------------------------------------------------
# Text normalization and whole-word tokenization
# ---------------------------------------------------------------------------

def _is_word_char(ch):
    """Letters, digits and Devanagari matras count as part of a word."""
    return unicodedata.category(ch)[0] in ("L", "M", "N")


def _tokenize(text):
    """Split text into whole-word tokens (Devanagari matras stay attached)."""
    text = unicodedata.normalize("NFC", str(text or ""))
    # Convert Devanagari digits (०-९) to normal digits so parsing is easier.
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))

    tokens = []
    current = []
    for ch in text:
        if _is_word_char(ch):
            current.append(ch)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


def _norm_token(token):
    """Lowercase and collapse most repeated letters (bukhaar -> bukhar, saans -> sans).

    Repeated "e" is kept so words like "teen" (3) and "ten" (10) stay distinct.
    """
    token = unicodedata.normalize("NFC", token).casefold()
    if token.isascii() and token.isalpha():
        token = re.sub(r"([^e])\1+", r"\1", token)
    return token


def _norm_tokens(tokens):
    return [_norm_token(t) for t in tokens]


def _norm_phrase(phrase):
    # Phrases become token tuples, so "fits" can never match inside "benefits".
    return tuple(_norm_tokens(_tokenize(phrase)))


# ---------------------------------------------------------------------------
# Number, age and duration vocabulary (English, Hinglish, Hindi)
# ---------------------------------------------------------------------------

_NUMBER_WORD_SOURCES = {
    0: ["zero", "shunya", "शून्य"],
    1: ["one", "ek", "एक"],
    2: ["two", "do", "दो"],
    3: ["three", "teen", "tin", "तीन"],
    4: ["four", "char", "chaar", "चार"],
    5: ["five", "paanch", "panch", "पांच", "पाँच"],
    6: ["six", "chhe", "che", "chah", "छह", "छे"],
    7: ["seven", "saat", "sat", "सात"],
    8: ["eight", "aath", "ath", "आठ"],
    9: ["nine", "nau", "नौ"],
    10: ["ten", "das", "दस"],
    11: ["eleven", "gyarah", "ग्यारह"],
    12: ["twelve", "barah", "बारह"],
    13: ["thirteen", "terah", "तेरह"],
    14: ["fourteen", "chaudah", "चौदह"],
    15: ["fifteen", "pandrah", "पंद्रह"],
    16: ["sixteen", "solah", "सोलह"],
    17: ["seventeen", "satrah", "सत्रह"],
    18: ["eighteen", "atharah", "अठारह"],
    19: ["nineteen", "unnis", "उन्नीस"],
    20: ["twenty", "bees", "बीस"],
    25: ["twentyfive", "pachees", "पच्चीस"],
    30: ["thirty", "tees", "तीस"],
    40: ["forty", "chalees", "चालीस"],
    50: ["fifty", "pachas", "पचास"],
    60: ["sixty", "saath", "साठ"],
    70: ["seventy", "sattar", "सत्तर"],
    80: ["eighty", "assi", "अस्सी"],
    90: ["ninety", "nabbe", "नब्बे"],
    100: ["hundred", "sau", "सौ"],
}
NUMBER_WORDS = {
    _norm_token(word): value
    for value, words in _NUMBER_WORD_SOURCES.items()
    for word in words
}


def _normalized_set(words):
    return {_norm_token(w) for w in words}


DAY_UNITS = _normalized_set(["day", "days", "din", "deen", "diwas", "दिन", "दिवस"])
WEEK_UNITS = _normalized_set(["week", "weeks", "hafta", "hafte", "haftey", "हफ्ता", "हफ्ते", "सप्ताह"])
MONTH_UNITS = _normalized_set(["month", "months", "mahina", "mahine", "maheena", "महीना", "महीने", "मास"])
YEAR_UNITS = _normalized_set(["year", "years", "yr", "yrs", "saal", "sal", "varsh", "baras", "साल", "वर्ष", "बरस"])
ALL_UNITS = DAY_UNITS | WEEK_UNITS | MONTH_UNITS | YEAR_UNITS

AGE_CUES = _normalized_set(["age", "aged", "umar", "umra", "umr", "उम्र", "आयु", "वय"])
AGE_LINKERS = _normalized_set(["is", "hai", "h", "ka", "ki", "ke", "है", "का", "की", "के"])
AGE_FOLLOW_WORDS = _normalized_set([
    "old", "ka", "ki", "ke", "का", "की", "के",
    "baccha", "bacche", "bachha", "bachhe", "बच्चा", "बच्चे", "बच्ची",
])
DURATION_CUES = _normalized_set(["se", "से", "since", "from", "last", "past"])
DURATION_WORDS = {
    _norm_token("aaj"): 0,
    _norm_token("today"): 0,
    _norm_token("kal"): 1,
    _norm_token("yesterday"): 1,
    _norm_token("parso"): 2,
    _norm_token("parson"): 2,
    _norm_token("आज"): 0,
    _norm_token("कल"): 1,
    _norm_token("परसों"): 2,
}

FILLER_WORDS = _normalized_set(RULES.get("filler_words", []))


# ---------------------------------------------------------------------------
# Rule matching
# ---------------------------------------------------------------------------

def _build_patterns():
    patterns = []
    for category in ("red_flags", "symptoms"):
        for item in RULES.get(category, []):
            seen = set()
            for phrase in item.get("words", []):
                tokens = _norm_phrase(phrase)
                if tokens and tokens not in seen:
                    seen.add(tokens)
                    patterns.append((category, item, tokens))
    # Longer phrases win, e.g. "ek taraf kamzori" before "kamzori".
    patterns.sort(key=lambda entry: len(entry[2]), reverse=True)
    return patterns


_PATTERNS = _build_patterns()


def _match_rules(tokens):
    """Find whole-word/phrase rule matches. Returns (matches, covered_indices)."""
    covered = [False] * len(tokens)
    matches = []

    for category, item, phrase in _PATTERNS:
        length = len(phrase)
        for start in range(0, len(tokens) - length + 1):
            if tuple(tokens[start:start + length]) != phrase:
                continue
            # Skip if part of this phrase was already claimed by a longer phrase.
            if any(covered[start:start + length]):
                continue
            for index in range(start, start + length):
                covered[index] = True
            matches.append((start, category, item))

    matches.sort(key=lambda entry: entry[0])
    return matches, covered


# ---------------------------------------------------------------------------
# Age and duration extraction
# ---------------------------------------------------------------------------

def _is_number(token):
    return token.isdigit() or token in NUMBER_WORDS


def _number_value(token):
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS[token]


def _extract_age_duration(tokens, covered):
    """Extract age and duration in days from tokens. Marks parsed tokens covered."""
    age = None
    duration_days = None
    n = len(tokens)

    for i, token in enumerate(tokens):
        if _is_number(token) and i + 1 < n and tokens[i + 1] in ALL_UNITS:
            value = _number_value(token)
            unit = tokens[i + 1]
            nxt = tokens[i + 2] if i + 2 < n else None

            # Look back past small linkers ("age is 70 years").
            prev_index = i - 1
            while prev_index >= 0 and tokens[prev_index] in AGE_LINKERS:
                prev_index -= 1
            prev = tokens[prev_index] if prev_index >= 0 else None

            is_age_context = prev in AGE_CUES or nxt in AGE_FOLLOW_WORDS
            is_duration_context = nxt in DURATION_CUES or prev in DURATION_CUES

            covered.update((i, i + 1))
            if nxt in AGE_FOLLOW_WORDS or nxt in DURATION_CUES:
                covered.add(i + 2)

            if unit in YEAR_UNITS:
                if is_age_context and not is_duration_context:
                    if age is None:
                        age = value
                elif is_duration_context:
                    if duration_days is None:
                        duration_days = value * 365
                else:
                    # A bare "5 saal" is treated as age.
                    if age is None:
                        age = value
            elif unit in MONTH_UNITS:
                if is_age_context and nxt not in DURATION_CUES:
                    # e.g. "6 mahine ka baccha" -> about 0.5 years old.
                    if age is None:
                        age = round(value / 12.0, 2)
                elif duration_days is None:
                    duration_days = value * 30
            elif unit in WEEK_UNITS:
                if duration_days is None:
                    duration_days = value * 7
            else:  # day units
                if duration_days is None:
                    duration_days = value

        elif token in AGE_CUES:
            covered.add(i)
            j = i + 1
            while j < n and tokens[j] in AGE_LINKERS:
                covered.add(j)
                j += 1
            # "umar 70" (number without a unit after the age cue).
            if j < n and _is_number(tokens[j]):
                has_unit = j + 1 < n and tokens[j + 1] in ALL_UNITS
                if not has_unit and age is None:
                    age = _number_value(tokens[j])
                    covered.add(j)

        elif token in DURATION_WORDS and duration_days is None:
            # Standalone duration words like "aaj" / "yesterday" / "kal".
            duration_days = DURATION_WORDS[token]
            covered.add(i)

    return age, duration_days


# ---------------------------------------------------------------------------
# Public triage API
# ---------------------------------------------------------------------------

def triage(text, age=None, duration_days=None):
    """Return draft triage result for free text.

    Parameters:
        text: patient complaint in English, Hindi or Hinglish.
        age: optional age in years (overrides age found in text).
        duration_days: optional duration in days (overrides text).

    Returns a dict with:
        level (GREEN/YELLOW/RED), reason, symptoms (ids for read-back),
        red_flags, age, duration_days, read_back, unclear, rules_status,
        doctor_validated.
    """
    raw_tokens = _tokenize(text)
    norm_tokens = _norm_tokens(raw_tokens)

    matches, covered_flags = _match_rules(norm_tokens)
    covered = {i for i, flag in enumerate(covered_flags) if flag}
    extracted_age, extracted_duration = _extract_age_duration(norm_tokens, covered)

    final_age = age if age is not None else extracted_age
    final_duration = duration_days if duration_days is not None else extracted_duration

    red_items = []
    symptom_items = []
    seen_ids = set()
    for _start, category, item in matches:
        key = (category, item["id"])
        if key in seen_ids:
            continue
        seen_ids.add(key)
        if category == "red_flags":
            red_items.append(item)
        else:
            symptom_items.append(item)

    red_ids = [item["id"] for item in red_items]
    symptom_ids = [item["id"] for item in symptom_items]

    # Any leftover non-filler token means the input was partly unclear.
    unclear = [
        raw_tokens[i]
        for i in range(len(norm_tokens))
        if i not in covered and norm_tokens[i] not in FILLER_WORDS
    ]

    # Red flags always win, no matter what else was said.
    unclear_noted = False
    if red_items:
        level = "RED"
        reason = "Red flag: " + ", ".join(red_ids)
    elif symptom_items:
        level = max((item["level"] for item in symptom_items), key=lambda lvl: LEVEL_ORDER[lvl])
        reason = "Symptoms: " + ", ".join(symptom_ids)

        # Only GREEN is raised to YELLOW; YELLOW never becomes GREEN.
        raises = []
        if level == "GREEN" and final_age is not None and (final_age < 5 or final_age > 65):
            raises.append("age rule: under 5 or over 65")
        if level == "GREEN" and final_duration is not None and final_duration >= 3:
            raises.append("duration: 3+ days")
        if level == "GREEN" and unclear:
            raises.append("unclear words: " + ", ".join(unclear))
            unclear_noted = True
        if raises:
            level = "YELLOW"
            reason += " (" + "; ".join(raises) + ")"
    else:
        # Nothing understood, or only fillers: never GREEN.
        level = "YELLOW"
        reason = "Not understood; ask again or see a health worker"

    # Mention unclear words for YELLOW results too (but never duplicate them).
    if unclear and not unclear_noted and not red_items:
        reason += " (unclear words: " + ", ".join(unclear) + ")"
        if symptom_items:
            # A partly unclear input must never be GREEN.
            level = "YELLOW"

    reason += " [draft rules, not doctor-validated]"

    # Human-readable summary for read-back (e.g. "fever, cough").
    understood_labels = [
        item.get("label", item["id"])
        for _start, _category, item in matches
        if item["id"] in set(red_ids + symptom_ids)
    ]
    # Remove duplicates while keeping order.
    read_back_labels = []
    for label in understood_labels:
        if label not in read_back_labels:
            read_back_labels.append(label)

    return {
        "level": level,
        "reason": reason,
        "symptoms": symptom_ids,
        "red_flags": red_ids,
        "age": final_age,
        "duration_days": final_duration,
        "read_back": ", ".join(read_back_labels),
        "unclear": unclear,
        "rules_status": RULE_STATUS,
        "doctor_validated": DOCTOR_VALIDATED,
    }


# Keep the old helper available in case another module imports it.
def find_ids(text, groups):
    """Return matching rule items from groups using whole-word matching."""
    norm_tokens = _norm_tokens(_tokenize(text))
    found = []
    for item in groups:
        for phrase in item.get("words", []):
            phrase_tokens = list(_norm_phrase(phrase))
            length = len(phrase_tokens)
            if length and any(
                norm_tokens[i:i + length] == phrase_tokens
                for i in range(len(norm_tokens) - length + 1)
            ):
                found.append(item)
                break
    return found
