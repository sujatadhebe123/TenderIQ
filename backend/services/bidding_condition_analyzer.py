import re
from collections import defaultdict


CATEGORY_KEYWORDS = {
    "penalties": ["penalty", "liquidated damages", "delay charges", "late delivery", "forfeiture", "ld clause"],
    "financial": ["emd", "earnest money", "security deposit", "bid security", "bank guarantee", "tender fee", "pbg", "performance security", "taxes"],
    "eligibility": ["experience", "eligible", "eligibility", "qualification", "turnover", "manufacturer", "registration", "past performance"],
    "documentation": ["technical documents", "documents", "certificate", "gst", "pan", "authorization", "declaration", "proof"],
    "deadline": ["last date", "deadline", "due date", "submission date", "bid closing", "opening date", "submission of bids", "bid validity"],
    "inspection": ["inspection", "witness performance testing", "testing at the manufacturer's works"],
    "payment": ["payment", "advance payment", "payment terms", "invoice"],
    "contract": ["warranty", "guarantee", "maintenance", "contract period", "defect liability"],
    "delivery": ["delivery", "dispatch", "installation", "commissioning", "completion period", "delivery schedule"],
}

CRITICAL_KEYWORDS = [
    "mandatory", "must be submitted", "shall be submitted", "disqualification",
    "rejected", "forfeiture", "emd", "earnest money", "last date", "deadline",
    "minimum eligibility", "minimum qualification", "not be permitted after",
    "no bid can be modified after", "bid security", "performance security",
    "must be listed",
]
IMPORTANT_KEYWORDS = [
    "warranty", "guarantee", "penalty", "liquidated damages", "delivery",
    "installation", "commissioning", "payment", "security deposit",
    "inspection", "witness performance testing",
    "bank guarantee", "completion period", "pbg", "liquidated damages",
    "inspection", "testing", "bid validity", "deviation", "taxes",
]
ROUTINE_KEYWORDS = ["office address", "contact details", "general information", "office location", "routine"]

MINIMUM_EXPERIENCE_PATTERNS = [
    r"\bminimum\s+\d+\s+years?\s+of\s+experience\b",
    r"\bminimum\s+experience\s+of\s+\d+\s+years?\b",
    r"\bat\s+least\s+\d+\s+years?\s+of\s+experience\b",
    r"\b\d+\s+years?\s+of\s+minimum\s+experience\b",
    r"\bminimum\s+of\s+\d+\s+years?\s+experience\b",
    r"\bmust\s+have\s+\d+\s+years?\s+of\s+experience\b",
    r"\bminimum\s+\d+\s+years?\s+experience\b",
    r"\bexperience\s*:\s*minimum\s+\d+\s+years?\b",
    r"\bexperience\s*:\s*minimum\s+of\s+\d+\s+years?\b",
    r"\bexperience\s*:\s*at\s+least\s+\d+\s+years?\b",
]

SECTION_HEADINGS = {
    "warranty and payment", "bidder eligibility", "eligibility criteria",
    "technical specifications", "commercial conditions", "general terms and conditions",
    "terms and conditions", "delivery terms", "payment terms",
    "penalties and liquidated damages", "submission deadline",
    "technical and qualification requirements",
}

# Labels and pricing-schedule prompts are not complete tender conditions.
INCOMPLETE_LABELS = {
    "emd", "gst number", "delivery address plant", "delivery address",
    "document emd security fee detail", "financial", "gst in",
    "gst in as per hsn code", "gst as per hsn code",
    "gst in as per hsn sac code", "total delivery cost including gst",
    "total dilivery cost including gst", "gst in as per sac code for",
    "gst in as per sac code", "delivery cost including supervision of erection commissioning charges per uom",
    "delivery cost including supervision of erection and commissioning charges per uom",
    "any other information pertaining to gst implementation",
}

# These are pump/accessory specification fragments, not commercial bid terms.
TECHNICAL_ACCESSORY_TERMS = (
    "companion flange", "pressure gauge", "suction and delivery",
    "suction& delivery", "impeller", "pump casing", "shaft material",
)

PRICING_SCHEDULE_TERMS = (
    "gst in % as per hsn", "gst in % as per sac", "total dilivery cost",
    "total delivery cost", "delivery cost including supervision",
    "delivery address / plant", "delivery address/plant",
)


def normalize_text(text):
    text = str(text or "").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text.lower()).strip()


def has_minimum_experience(condition):
    normalized = normalize_text(condition)
    return any(re.search(pattern, normalized) for pattern in MINIMUM_EXPERIENCE_PATTERNS)


def _clean_condition(text):
    text = str(text or "").replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    # Remove common OCR artefacts at the end, but preserve meaningful punctuation.
    text = re.sub(r"[\s|]+$", "", text)
    return text


def is_section_heading(text):
    if not text or not str(text).strip():
        return False
    normalized = normalize_text(text)
    normalized = re.sub(
        r"^\s*(?:[a-z]?\d+(?:\.\d+)*|(?:annexure|annex)\s+[a-z0-9]+)\s*[-:.)–—]*\s*",
        "", normalized, flags=re.IGNORECASE
    )
    normalized = normalized.replace("–", " ").replace("—", " ")
    normalized = re.sub(r"[\s:;,.()\[\]-]+$", "", normalized)
    return normalize_text(normalized) in SECTION_HEADINGS


def is_incomplete_or_irrelevant_condition(condition, item=None):
    """Conservative noise filter; does not discard substantive clauses."""
    text = _clean_condition(condition)
    n = normalize_text(text)
    if not n or is_section_heading(text):
        return True
    if n in INCOMPLETE_LABELS:
        return True
    if re.fullmatch(r"clause\s+\d+\s*[-–—:]?\s*(?:delivery|payment|warranty|emd|inspection):?", n):
        return True
    if n in {"vendor technical deviation note", "vendor deviation note", "supplier deviation note"}:
        return True
    if any(term in n for term in TECHNICAL_ACCESSORY_TERMS):
        return True
    # Ignore isolated form labels and short field prompts.
    if re.fullmatch(r"(?:gst|pan|emd|tender fee|security deposit|delivery|payment|warranty)\s*(?:number|no\.?|details?|in\s*%?)?", n):
        return True
    # Procurement pricing schedule prompts are item-level quote fields, not bid clauses.
    if any(term in n for term in PRICING_SCHEDULE_TERMS):
        return True
    # A fragment with no verb/condition and no value is not actionable.
    if len(n.split()) <= 3 and not re.search(
        r"\b(?:not applicable|mandatory|required|shall|must|within|days?|weeks?|%|rs\.?|inr)\b", n
    ):
        return True
    # Common OCR/table header debris.
    if n in {"financial", "eligibility", "documentation", "delivery", "contract", "deadline"}:
        return True
    return False


def classify_category(condition):
    normalized = normalize_text(condition)
    # Prefer more specific categories where keyword overlap exists.
    if any(k in normalized for k in CATEGORY_KEYWORDS["penalties"]):
        return "penalties"
    if any(k in normalized for k in CATEGORY_KEYWORDS["financial"]):
        return "financial"
    if any(k in normalized for k in CATEGORY_KEYWORDS["deadline"]):
        return "deadline"
    if any(k in normalized for k in CATEGORY_KEYWORDS["inspection"]):
        return "inspection"
    if any(k in normalized for k in CATEGORY_KEYWORDS["eligibility"]):
        return "eligibility"
    if any(k in normalized for k in CATEGORY_KEYWORDS["payment"]):
        return "payment"
    if any(k in normalized for k in CATEGORY_KEYWORDS["contract"]):
        return "contract"
    if any(k in normalized for k in CATEGORY_KEYWORDS["delivery"]):
        return "delivery"
    if any(k in normalized for k in CATEGORY_KEYWORDS["documentation"]):
        return "documentation"
    return "other"


def classify_priority(condition, category):
    normalized = normalize_text(condition)
    matched_critical = [k for k in CRITICAL_KEYWORDS if k in normalized]
    matched_important = [k for k in IMPORTANT_KEYWORDS if k in normalized]
    matched_routine = [k for k in ROUTINE_KEYWORDS if k in normalized]

    if has_minimum_experience(normalized):
        return {
            "priority": "Critical",
            "reason": "Contains a minimum experience requirement that may determine bidder eligibility.",
            "matched_keywords": ["minimum experience requirement"],
        }
    if matched_critical:
        return {
            "priority": "Critical",
            "reason": "Contains a mandatory, financial security, deadline, or disqualification requirement.",
            "matched_keywords": matched_critical,
        }
    if matched_important:
        return {
            "priority": "Important",
            "reason": "Contains a significant contractual, financial, delivery, payment, or penalty condition.",
            "matched_keywords": matched_important,
        }
    if matched_routine:
        return {
            "priority": "Routine",
            "reason": "Contains general administrative or informational details.",
            "matched_keywords": matched_routine,
        }
    return {
        "priority": "Needs Review",
        "reason": "Priority could not be confidently determined from the extracted text.",
        "matched_keywords": [],
    }


def create_duplicate_key(condition):
    normalized = normalize_text(condition)
    normalized = re.sub(r"^\s*\d+\s*[\.\):\-]\s*", "", normalized)
    normalized = re.sub(r"https?://\S+", " URL ", normalized)
    # Normalize whitespace and punctuation only. Do not merge distinct values
    # such as different EMD amounts, delivery periods, or location clauses.
    normalized = re.sub(r"[^\w%./-]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def get_source_location(item):
    return {
        "source": item.get("source", "Unknown"),
        "page_number": item.get("page_number"),
        "sheet_name": item.get("sheet_name"),
        "row_number": item.get("row_number"),
        "extraction_method": item.get("extraction_method", "Unknown"),
    }


def detect_duplicate_conditions(conditions):
    grouped_conditions = defaultdict(list)
    for condition in conditions:
        key = condition.get("duplicate_key") or create_duplicate_key(condition.get("condition", ""))
        if key:
            grouped_conditions[key].append(condition)

    duplicate_groups = []
    duplicate_occurrences = 0
    for key, items in grouped_conditions.items():
        if len(items) <= 1:
            continue
        duplicate_occurrences += len(items) - 1
        duplicate_groups.append({
            "duplicate_key": key,
            "occurrence_count": len(items),
            "conditions": [item.get("condition", "") for item in items],
            "sources": list(dict.fromkeys(item.get("source", "Unknown") for item in items)),
            "source_locations": [get_source_location(item) for item in items],
        })

    total_conditions = len(conditions)
    return {
        "total_duplicate_groups": len(duplicate_groups),
        "duplicate_occurrences": duplicate_occurrences,
        "unique_condition_count": total_conditions - duplicate_occurrences,
        "duplicate_groups": duplicate_groups,
    }


def _merge_exact_duplicates(conditions):
    """Keep one exact clause in the display while retaining all source locations."""
    merged = {}
    for item in conditions:
        key = item["duplicate_key"]
        if key not in merged:
            copied = dict(item)
            copied["source_locations"] = [get_source_location(item)]
            copied["sources"] = [item.get("source", "Unknown")]
            merged[key] = copied
        else:
            current = merged[key]
            location = get_source_location(item)
            if location not in current["source_locations"]:
                current["source_locations"].append(location)
            source = item.get("source", "Unknown")
            if source not in current["sources"]:
                current["sources"].append(source)
    return list(merged.values())


def analyze_bidding_conditions(conditions):
    analyzed_conditions = []
    filtered_out = []

    for item in conditions or []:
        condition = _clean_condition(item.get("condition", ""))
        if is_incomplete_or_irrelevant_condition(condition, item):
            filtered_out.append({
                "condition": condition,
                "source": item.get("source", "Unknown"),
                "page_number": item.get("page_number"),
                "reason": "Incomplete label, pricing-schedule prompt, or technical accessory detail",
            })
            continue

        category = classify_category(condition)
        priority_result = classify_priority(condition, category)
        analyzed_conditions.append({
            "condition": condition,
            "category": category,
            "priority": priority_result["priority"],
            "priority_reason": priority_result["reason"],
            "matched_keywords": priority_result["matched_keywords"],
            "duplicate_key": create_duplicate_key(condition),
            "source": item.get("source", "Unknown"),
            "page_number": item.get("page_number"),
            "sheet_name": item.get("sheet_name"),
            "row_number": item.get("row_number"),
            "extraction_method": item.get("extraction_method", "Unknown"),
        })

    duplicate_analysis = detect_duplicate_conditions(analyzed_conditions)
    display_conditions = _merge_exact_duplicates(analyzed_conditions)

    priority_counts = {
        priority: sum(1 for item in display_conditions if item["priority"] == priority)
        for priority in ["Critical", "Important", "Routine", "Needs Review"]
    }

    return {
        "total_conditions": len(display_conditions),
        "raw_extracted_conditions": len(conditions or []),
        "filtered_out_count": len(filtered_out),
        "filtered_out_conditions": filtered_out,
        "unique_condition_count": len(display_conditions),
        "duplicate_analysis": duplicate_analysis,
        "priority_summary": priority_counts,
        "critical_conditions": priority_counts["Critical"],
        "important_conditions": priority_counts["Important"],
        "routine_conditions": priority_counts["Routine"],
        "review_required": priority_counts["Needs Review"],
        "conditions": display_conditions,
    }
