
import re
from collections import defaultdict

from services.conflict_detector import normalize_value


# =========================================================
# 1. REVISION KEYWORDS AND FIELD ALIASES
# =========================================================

REVISION_KEYWORDS = [
    "corrigendum",
    "amendment",
    "addendum",
    "revised tender",
    "revised specification",
    "revision notice",
    "tender modification",
    "tender revision",
]

FIELD_ALIASES = {
    "flow_rate": ["flow rate", "discharge", "capacity"],
    "head": ["total head", "head"],
    "motor_power": ["motor power", "power rating", "rated power"],
    "pump_type": ["pump type"],
    "material": ["material", "casing material", "wetted parts"],
    "quantity": ["quantity", "number of pumps", "no. of pumps"],
    "emd": [
    "earnest money deposit (emd)",
    "earnest money deposit",
    "emd amount",
    "bid security (emd)",
    "bid security amount",
    "bid security",
    "emd",
],
    "tender_fee": ["tender fee"],
    "delivery_period": ["delivery period", "delivery time", "delivery"],
    "warranty": ["warranty", "guarantee period"],
    "payment_terms": ["payment terms", "payment condition"],
    "submission_deadline": [
        "submission deadline",
        "bid submission deadline",
        "bid submission date",
        "last date for bid submission",
        "last date for submission",
        "deadline",
    ],
}

SORTED_ALIASES = sorted(
    [
        (field, alias)
        for field, aliases in FIELD_ALIASES.items()
        for alias in aliases
    ],
    key=lambda item: len(item[1]),
    reverse=True,
)

REMOVAL_KEYWORDS = [
    "deleted",
    "removed",
    "withdrawn",
    "cancelled",
    "canceled",
    "shall not apply",
    "is no longer applicable",
    "stands deleted",
]


# =========================================================
# 2. NORMALIZATION
# =========================================================

def normalize_label(label):
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(label).lower()
    ).strip()


def normalize_field_label(label):
    normalized = normalize_label(label)

    normalized = re.sub(
        r"^(revised|updated|modified|amended)\s+",
        "",
        normalized
    )

    for field, alias in SORTED_ALIASES:
        if normalized == normalize_label(alias):
            return field

    return None


def normalize_pump_id(value):
    if not value:
        return None

    match = re.search(
        r"\bP\s*[-_ ]?\s*(\d+)\b",
        str(value),
        flags=re.IGNORECASE
    )

    if match:
        return f"P-{match.group(1)}"

    return str(value).strip().upper()


def unique_values(records, field):
    values = []

    for record in records:
        value = record.get(field)

        if value is not None and value not in values:
            values.append(value)

    return values


def clean_value(value):
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    return value.strip(" \t\n\r;,")


# =========================================================
# 3. DOCUMENT TEXT AND PAGE SECTIONS
# =========================================================

def get_document_text(document):
    parts = []

    extracted_text = document.get("extracted_text", "")

    if extracted_text:
        parts.append(str(extracted_text))

    for page in document.get("pages", []) or []:
        page_text = page.get("extracted_text", "")

        if page_text:
            parts.append(str(page_text))

    return "\n".join(parts)


def get_document_sections(document):
    pages = document.get("pages", [])

    if pages:
        sections = []

        for page in pages:
            text = page.get("extracted_text", "")

            if text and text.strip():
                sections.append({
                    "text": text,
                    "page_number": page.get("page_number"),
                })

        if sections:
            return sections

    return [{
        "text": document.get("extracted_text", ""),
        "page_number": None,
    }]


# =========================================================
# 4. DOCUMENT CLASSIFICATION
# =========================================================

def classify_document(document):
    """
    Classify a document by its actual title/filename, not by a passing
    mention of words such as 'corrigendum' inside an original tender.
    """
    filename = str(document.get("filename", "Unknown"))
    filename_lower = filename.lower()
    text = get_document_text(document)
    nonempty_lines = [line.strip() for line in text.splitlines() if line.strip()]
    title_text = " ".join(nonempty_lines[:6]).lower()

    revision_title_patterns = (
        r"\bcorrigendum\b",
        r"\baddendum\b",
        r"\bamendment\b",
        r"\brevision\s+notice\b",
        r"\btender\s+modification\b",
        r"\brevised\s+tender\b",
    )
    filename_is_revision = bool(re.search(
        r"(?:^|[\s_\-])(corrigendum|addendum|amendment|revision[\s_\-]*notice)(?:[\s_\-]|\d|\.|$)",
        filename_lower
    ))
    title_is_revision = any(re.search(pattern, title_text, re.I) for pattern in revision_title_patterns)

    if filename_is_revision or title_is_revision:
        matched = [
            keyword for keyword in REVISION_KEYWORDS
            if keyword in filename_lower or keyword in title_text
        ]
        return {
            "document_type": "revision_candidate",
            "is_revision_candidate": True,
            "matched_keywords": matched or ["revision document title"]
        }

    is_vendor_document = bool(
        re.search(r"\b(vendor|supplier|bidder)\b", filename_lower)
        or re.search(
            r"\b(vendor|supplier|bidder)\s+(?:technical\s+)?"
            r"(?:deviation|proposal|submission|data\s+sheet)\b",
            title_text,
            re.I
        )
    )
    if is_vendor_document:
        return {
            "document_type": "vendor_submission",
            "is_revision_candidate": False,
            "matched_keywords": ["vendor/supplier submission"]
        }

    return {
        "document_type": "original_or_other",
        "is_revision_candidate": False,
        "matched_keywords": [],
    }


# =========================================================
# 5. TENDER REFERENCE EXTRACTION
# =========================================================

def extract_document_references(document_or_text, filename=None):

    if isinstance(document_or_text, dict):
        document = document_or_text
        text = get_document_text(document)
        filename = document.get("filename", filename or "")
        structured_references = (
            document.get("structured_data", {}) or {}
        ).get("tender_references", []) or []
    else:
        structured_references = []
        text = str(document_or_text or "")
        filename = filename or ""

    patterns = [
        (
            r"\b(?:tender\s*(?:reference|ref(?:erence)?))"
            r"\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/_-]*)"
        ),
        (
            r"\btender\s*(?:no\.?|number|id)"
            r"\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/_-]*)"
        ),
        (
            r"\b(?:nit|bid|rfp)\s*"
            r"(?:no\.?|number|id|ref(?:erence)?)"
            r"\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/_-]*)"
        ),
        (
            r"\btender\s*[:#\-]\s*"
            r"([A-Z0-9][A-Z0-9/_-]*)"
        ),
    ]

    references = list(structured_references)

    for pattern in patterns:
        references.extend(
            re.findall(
                pattern,
                text,
                flags=re.IGNORECASE
            )
        )

    def clean_references(items):
        cleaned = []

        for item in items:
            value = str(item).strip(" .,:;()[]{}").upper()

            if value and value not in cleaned:
                cleaned.append(value)

        return cleaned

    explicit = clean_references(references)

    if explicit:
        return explicit

    filename_pattern = (
        r"\b(?:tender|corrigendum|amendment|addendum)"
        r"[_\-\s]+([A-Z0-9][A-Z0-9/_-]*)"
    )

    fallback = re.findall(
        filename_pattern,
        str(filename or ""),
        flags=re.IGNORECASE
    )

    return clean_references(fallback)


# =========================================================
# 6. PUMP IDENTIFICATION
# =========================================================

PUMP_PATTERN = re.compile(
    r"\bP\s*[-_ ]?\s*(\d+)\b",
    flags=re.IGNORECASE
)


def find_pump_id(text):
    match = PUMP_PATTERN.search(str(text))

    if match:
        return f"P-{match.group(1)}"

    return None


# =========================================================
# 7. FIELD LABEL MATCHING
# =========================================================

def build_field_pattern():
    alternatives = []

    for _, alias in SORTED_ALIASES:
        escaped = re.escape(alias)
        escaped = escaped.replace(r"\ ", r"\s+")
        alternatives.append(escaped)

    return re.compile(
        r"(?<![a-z0-9])"
        r"(?:revised\s+|updated\s+|amended\s+)?"
        r"(" + "|".join(alternatives) + r")"
        r"\s*:",
        flags=re.IGNORECASE
    )


FIELD_PATTERN = build_field_pattern()



def extract_labelled_fields_from_line(line):

    matches = list(FIELD_PATTERN.finditer(line))

    if not matches:
        return []

    records = []

    for index, match in enumerate(matches):

        alias = match.group(1)
        field = normalize_field_label(alias)

        if not field:
            continue

        value_start = match.end()

        if index + 1 < len(matches):
            value_end = matches[index + 1].start()
        else:
            value_end = len(line)

        raw_value = line[value_start:value_end]

        # Stop extraction at the next sentence.
        raw_value = re.split(
            r"(?<=[.!?])\s+(?=[A-Z])",
            raw_value,
            maxsplit=1
        )[0]

        value = clean_value(raw_value)

        if value:
            records.append({
                "field": field,
                "original_label": alias,
                "value": value,
            })

    return records



# =========================================================
# 8. EXPLICIT OLD AND NEW VALUE EXTRACTION
# =========================================================


def extract_explicit_revision_values(line):

    records = []

    # =====================================================
    # 1. REVISED FROM OLD VALUE TO NEW VALUE
    # =====================================================

    # Examples:
    # Delivery period is revised from 120 days to 100 days.
    # EMD is revised from INR 75,000 to INR 90,000.

    for field, aliases in FIELD_ALIASES.items():

        for alias in aliases:

            alias_pattern = re.escape(alias).replace(
                r"\ ",
                r"\s+"
            )

            pattern = (
                r"\b" + alias_pattern +
                r"\b\s+(?:is\s+)?"
                r"(?:hereby\s+)?"
                r"(?:revised|changed|modified|increased|reduced|extended)"
                r"\s+from\s+(.+?)\s+to\s+(.+?)"
                r"(?=\.\s|$|;)"
            )

            match = re.search(
                pattern,
                line,
                flags=re.IGNORECASE
            )

            if match:
                records.append({
                    "field": field,
                    "original_label": alias,
                    "value": clean_value(match.group(2)),
                    "previous_value": clean_value(match.group(1)),
                })

    # =====================================================
    # 2. INSTEAD OF FORMAT
    # =====================================================

    # Example:
    # Revised capacity: 160 m3/hr (instead of 150 m3/hr).

    for item in extract_labelled_fields_from_line(line):

        instead_match = re.search(
            r"(.+?)\s*\(\s*instead\s+of\s+(.+?)\s*\)",
            item["value"],
            flags=re.IGNORECASE
        )

        if instead_match:
            records.append({
                "field": item["field"],
                "original_label": item["original_label"],
                "value": clean_value(instead_match.group(1)),
                "previous_value": clean_value(instead_match.group(2)),
            })

    # =====================================================
    # 2B. LABELLED NARRATIVE REVISION WORDING
    # =====================================================

    # Examples:
    # P-101 flow rate: The earlier value of 150 m3/hr is revised to 160 m3/hr.
    # P-102 motor power: The value remains 22 kW.
    for item in extract_labelled_fields_from_line(line):
        value_text = item["value"]

        earlier = re.search(
            r"(?:the\s+)?earlier\s+value\s+of\s+(.+?)\s+"
            r"(?:is\s+)?(?:hereby\s+)?revised\s+to\s+(.+)$",
            value_text,
            re.I
        )
        if earlier:
            records.append({
                "field": item["field"],
                "original_label": item["original_label"],
                "value": clean_value(earlier.group(2)),
                "previous_value": clean_value(earlier.group(1)),
            })
            continue

        unchanged = re.search(
            r"(?:the\s+)?value\s+(?:remains|remain|is\s+unchanged(?:\s+at)?)\s+(.+)$",
            value_text,
            re.I
        )
        if unchanged:
            records.append({
                "field": item["field"],
                "original_label": item["original_label"],
                "value": clean_value(unchanged.group(1)),
                "explicitly_unchanged": True,
            })

    # =====================================================
    # 3. INDIVIDUAL UNCHANGED VALUES
    # =====================================================

    # Examples:
    # Total head remains 60 m.
    # Capacity remains 90 m3/hr.

    for field, aliases in FIELD_ALIASES.items():

        for alias in aliases:

            alias_pattern = re.escape(alias).replace(
                r"\ ",
                r"\s+"
            )

            pattern = (
                r"\b" + alias_pattern +
                r"\b\s+(?:remains|remain|continues\s+to\s+be)"
                r"\s+(.+?)(?=\.\s|$|;)"
            )

            match = re.search(
                pattern,
                line,
                flags=re.IGNORECASE
            )

            if match:
                records.append({
                    "field": field,
                    "original_label": alias,
                    "value": clean_value(match.group(1)),
                    "explicitly_unchanged": True,
                })

    # =====================================================
    # 4. COMBINED UNCHANGED PUMP REQUIREMENTS
    # =====================================================

    # Example:
    # Existing requirement of 90 m3/hr, 45 m and
    # 22 kW remains applicable.

    existing_match = re.search(
        r"existing\s+requirement\s+of\s+"
        r"(.+?),\s*"
        r"(.+?)\s+and\s+"
        r"(.+?)\s+remains\s+applicable",
        line,
        flags=re.IGNORECASE
    )

    if existing_match:

        unchanged_fields = [
            ("flow_rate", existing_match.group(1)),
            ("head", existing_match.group(2)),
            ("motor_power", existing_match.group(3)),
        ]

        for field, value in unchanged_fields:

            records.append({
                "field": field,
                "original_label": field,
                "value": clean_value(value),
                "explicitly_unchanged": True,
            })

    # =====================================================
    # 5. SUBMISSION DEADLINE EXTENSION
    # =====================================================

    # Example:
    # Deadline is extended to 27 December 2026.

    deadline_match = re.search(
        r"(?:submission\s+deadline|bid\s+submission\s+deadline|"
        r"deadline|last\s+date\s+for\s+bid\s+submission)"
        r".*?(?:extended|postponed|changed|revised)"
        r"\s+to\s+(.+?)(?=\.\s|$|;)",
        line,
        flags=re.IGNORECASE
    )

    if deadline_match:

        records.append({
            "field": "submission_deadline",
            "original_label": "submission deadline",
            "value": clean_value(deadline_match.group(1)),
        })

    # =====================================================
    # 6. REMOVE DUPLICATE RECORDS
    # =====================================================

    unique = []
    seen = set()

    for record in records:

        key = (
            record["field"],
            record.get("value"),
            record.get("previous_value"),
            record.get("explicitly_unchanged", False),
        )

        if key not in seen:

            seen.add(key)
            unique.append(record)

    return unique



# =========================================================
# 9. LOGICAL LINE PREPARATION
# =========================================================

def prepare_logical_lines(text):
    """
    Join wrapped PDF lines when a sentence continues
    onto the next line.

    This is important for values such as:

    EMD is revised from INR 75,000
    to INR 90,000.

    The function retains section headings and pump tags
    as separate lines.
    """

    raw_lines = [
        line.strip()
        for line in str(text or "").splitlines()
        if line.strip()
    ]

    result = []

    for line in raw_lines:

        if not result:
            result.append(line)
            continue

        previous = result[-1]

        is_heading = bool(
            re.match(
                r"^\s*\d*\.?\s*(?:(?:revised|updated|amended)\s+)?"
                r"(commercial conditions|commercial|submission|"
                r"bidder eligibility|eligibility|scope of work|"
                r"general conditions|revised pump requirement)",
                line,
                flags=re.IGNORECASE
            )
        )

        starts_new_pump = bool(find_pump_id(line))

        starts_new_section = bool(
            re.match(r"^\s*\d+\.\s+", line)
        )

        if is_heading or starts_new_pump or starts_new_section:
            result.append(line)
            continue

        # Join continuation lines where the previous line
        # does not appear to have completed a sentence.
        if not re.search(r"[.!?;]\s*$", previous):
            result[-1] = previous + " " + line
        else:
            result.append(line)

    return result


# =========================================================
# 10. REQUIREMENT EXTRACTION
# =========================================================

def extract_requirement_values(document):
    source = document.get("filename", "Unknown")
    records = []

    # Excel structured records are authoritative for their own table cells.
    structured_data = document.get("structured_data") or {}
    for record in structured_data.get("pump_requirements", []) or []:
        field = record.get("field")
        value = record.get("value")
        if not field or value is None:
            continue
        records.append({
            "field": field,
            "pump_id": normalize_pump_id(record.get("pump_name")),
            "value": str(value).strip(),
            "source": source,
            "page_number": None,
            "sheet_name": record.get("sheet_name"),
            "row_number": record.get("row_number"),
            "column_name": record.get("column_name"),
        })

    sections = get_document_sections(document)
    current_pump = None

    for section in sections:
        logical_lines = prepare_logical_lines(section["text"])

        for line in logical_lines:
            line = line.strip()
            if not line:
                continue

            # Commercial clauses are not pump-specific unless explicitly tagged.
            if re.match(
                r"^\s*(?:clause\s+\d+\s*[-–—:]?\s*)?"
                r"(commercial|commercial conditions|delivery|delivery period|"
                r"payment|warranty|emd|tender fee|bid validity|eligibility|"
                r"submission|general conditions)\b",
                line,
                re.I
            ):
                current_pump = None

            detected_pump = find_pump_id(line)
            if detected_pump:
                current_pump = detected_pump

            revision_records = extract_explicit_revision_values(line)
            labelled_records = extract_labelled_fields_from_line(line)

            revision_fields = {item["field"] for item in revision_records}

            for item in revision_records:
                records.append({
                    **item,
                    "pump_id": current_pump,
                    "source": source,
                    "page_number": section["page_number"],
                })

            for item in labelled_records:
                if item["field"] in revision_fields:
                    continue
                if re.search(r"\binstead\s+of\b", item["value"], re.I):
                    continue
                records.append({
                    **item,
                    "pump_id": current_pump,
                    "source": source,
                    "page_number": section["page_number"],
                })

    return records


# =========================================================
# 11. EXPLICIT REMOVAL DETECTION
# =========================================================

def detect_explicitly_removed_fields(document):

    removed_fields = set()

    for section in get_document_sections(document):

        for line in section["text"].splitlines():

            normalized_line = normalize_label(line)

            has_removal_keyword = any(
                normalize_label(keyword) in normalized_line
                for keyword in REMOVAL_KEYWORDS
            )

            if not has_removal_keyword:
                continue

            for field, aliases in FIELD_ALIASES.items():

                if any(
                    normalize_label(alias) in normalized_line
                    for alias in aliases
                ):
                    removed_fields.add(field)

    return list(removed_fields)


# =========================================================
# 12. VALUE NORMALIZATION
# =========================================================



# =========================================================
# 12. VALUE NORMALIZATION
# =========================================================



# =========================================================
# 12. VALUE NORMALIZATION
# =========================================================

def normalize_revision_value(field, value):

    if value is None:
        return None

    cleaned_value = str(value).strip()

    cleaned_value = re.sub(r"[.,;:]+$", "", cleaned_value)
    cleaned_value = re.sub(r"\s+", " ", cleaned_value).strip()

    if field == "delivery_period":
        cleaned_value = re.sub(
            r"\s+from\s+(?:the\s+)?purchase\s+order$",
            "",
            cleaned_value,
            flags=re.IGNORECASE
        ).strip()
        cleaned_value = re.sub(r"^within\s+", "", cleaned_value, flags=re.IGNORECASE)

    return normalize_value(cleaned_value, field)


def display_values(values):

    if not values:
        return None

    if len(values) == 1:
        return values[0]

    return values




# =========================================================
# 13. COMPARE ORIGINAL AND REVISED REQUIREMENTS
# =========================================================

def compare_requirements(
    original_records,
    revised_records,
    explicitly_removed_fields=None,
):

    if explicitly_removed_fields is None:
        explicitly_removed_fields = []

    original_by_key = defaultdict(list)
    revised_by_key = defaultdict(list)

    for record in original_records:

        key = (
            record.get("pump_id"),
            record["field"]
        )

        original_by_key[key].append(record)

    for record in revised_records:

        key = (
            record.get("pump_id"),
            record["field"]
        )

        revised_by_key[key].append(record)

    all_keys = (
        set(original_by_key)
        | set(revised_by_key)
    )

    changes = []

    for pump_id, field in sorted(
        all_keys,
        key=lambda item: (
            str(item[0] or ""),
            item[1]
        )
    ):

        original_items = original_by_key.get(
            (pump_id, field),
            []
        )

        revised_items = revised_by_key.get(
            (pump_id, field),
            []
        )

        original_values = unique_values(
            original_items,
            "value"
        )

        revised_values = unique_values(
            revised_items,
            "value"
        )

        explicit_old_values = unique_values(
            revised_items,
            "previous_value"
        )

        explicit_unchanged_values = [
            item.get("value")
            for item in revised_items
            if item.get("explicitly_unchanged")
        ]

        if not original_items and revised_items:

            status = "Added"

        elif original_items and not revised_items:

            status = (
                "Removed"
                if field in explicitly_removed_fields
                else "Not found in revision"
            )

        else:

            original_normalized = {
                normalize_revision_value(field, value)
                for value in original_values
            }

            revised_normalized = {
                normalize_revision_value(field, value)
                for value in revised_values
            }

            explicit_old_normalized = {
                normalize_revision_value(field, value)
                for value in explicit_old_values
            }

            explicit_unchanged_normalized = {
                normalize_revision_value(field, value)
                for value in explicit_unchanged_values
            }

            if explicit_old_normalized:

                if original_normalized.intersection(
                    explicit_old_normalized
                ):
                    status = "Changed"
                else:
                    status = "Review required"

            elif explicit_unchanged_normalized:

                if original_normalized.intersection(
                    explicit_unchanged_normalized
                ):
                    status = "Unchanged"
                else:
                    status = "Review required"

            elif original_normalized == revised_normalized:

                status = "Unchanged"

            else:

                status = "Changed"

        original_sources = [
            {
                "source": record.get("source"),
                "page_number": record.get("page_number"),
                "value": record.get("value"),
            }
            for record in original_items
        ]

        revised_sources = [
            {
                "source": record.get("source"),
                "page_number": record.get("page_number"),
                "value": record.get("value"),
                "previous_value": record.get("previous_value"),
            }
            for record in revised_items
        ]

        changes.append({
            "pump_id": pump_id,
            "field": field,
            "original_value": display_values(original_values),
            "revised_value": display_values(revised_values),
            "original_values": original_values,
            "revised_values": revised_values,
            "explicit_previous_values": explicit_old_values,
            "status": status,
            "original_source_locations": original_sources,
            "revised_source_locations": revised_sources,
        })

    return changes


# =========================================================
# 14. CHECK DOCUMENT RELATIONSHIP
# =========================================================

def check_document_relationship(original, revision):

    original_references = extract_document_references(
        original
    )

    revision_references = extract_document_references(
        revision
    )

    matching_references = sorted(
        set(original_references)
        & set(revision_references)
    )

    mismatched_references = (
        bool(original_references)
        and bool(revision_references)
        and not matching_references
    )

    if matching_references:

        return {
            "relationship_status": "Confirmed revision relationship",
            "confidence": "Reference match",
            "matching_references": matching_references,
            "original_references": original_references,
            "revision_references": revision_references,
            "comparison_allowed": True,
        }

    if mismatched_references:

        return {
            "relationship_status": "Reference mismatch",
            "confidence": "Conflicting references",
            "matching_references": [],
            "original_references": original_references,
            "revision_references": revision_references,
            "comparison_allowed": False,
        }

    return {
        "relationship_status": "Insufficient reference evidence",
        "confidence": "Manual verification required",
        "matching_references": [],
        "original_references": original_references,
        "revision_references": revision_references,
        "comparison_allowed": False,
    }


# =========================================================
# 15. BUILD REVISION REPORT
# =========================================================

def build_revision_report(
    original,
    revision,
    relationship,
    original_documents=None
):

    revised_records = extract_requirement_values(revision)

    source_documents = original_documents or [original]
    original_records = []
    for source_document in source_documents:
        original_records.extend(extract_requirement_values(source_document))

    original_document_label = (
        "Combined tender baseline (" +
        ", ".join(item.get("filename", "Unknown") for item in source_documents) +
        ")"
        if len(source_documents) > 1
        else original.get("filename")
    )

    explicitly_removed_fields = (
        detect_explicitly_removed_fields(revision)
    )

    changes = compare_requirements(
        original_records,
        revised_records,
        explicitly_removed_fields,
    )

    changed_count = sum(
        item["status"] == "Changed"
        for item in changes
    )

    unchanged_count = sum(
        item["status"] == "Unchanged"
        for item in changes
    )

    added_count = sum(
        item["status"] == "Added"
        for item in changes
    )

    removed_count = sum(
        item["status"] == "Removed"
        for item in changes
    )

    not_found_count = sum(
        item["status"] == "Not found in revision"
        for item in changes
    )

    review_count = sum(
        item["status"] == "Review required"
        for item in changes
    )

    return {
        "original_document": original_document_label,
        "original_documents": [
            item.get("filename", "Unknown") for item in source_documents
        ],
        "revision_document": revision.get("filename"),
        "relationship": relationship,
        "revision_authority": (
            "Reference match; authority still requires document verification"
            if relationship["matching_references"]
            else "Requires manual verification"
        ),
        "comparison_skipped": False,
        "total_changes": changed_count,
        "total_unchanged": unchanged_count,
        "total_added": added_count,
        "total_removed": removed_count,
        "total_not_found_in_revision": not_found_count,
        "total_review_required": review_count,
        "changes": changes,
    }


# =========================================================
# 16. MAIN REVISION ANALYZER
# =========================================================


def analyze_revisions(processed_documents):
    revision_candidates = []
    original_candidates = []
    excluded_annexures = []
    vendor_documents = []
    document_reports = []

    for document in processed_documents:
        classification = classify_document(document)
        filename = document.get("filename", "Unknown")
        references = extract_document_references(document)
        is_annexure = (
            "annexure" in filename.lower()
            or "annex" in filename.lower()
        )

        document_type = classification["document_type"]
        if is_annexure and not classification["is_revision_candidate"]:
            document_type = "annexure"

        document_reports.append({
            "filename": filename,
            "document_type": document_type,
            "matched_keywords": classification["matched_keywords"],
            "references": references,
        })

        if classification["is_revision_candidate"]:
            revision_candidates.append(document)
        elif document_type == "vendor_submission":
            vendor_documents.append(document)
        elif is_annexure:
            excluded_annexures.append(document)
        else:
            original_candidates.append(document)

    revision_reports = []
    excluded_pairs = []

    for revision in revision_candidates:
        matching_originals = []
        mismatched_originals = []
        for original in original_candidates:
            relationship = check_document_relationship(original, revision)
            if relationship["comparison_allowed"]:
                matching_originals.append((original, relationship))
            elif relationship["relationship_status"] == "Reference mismatch":
                mismatched_originals.append((original, relationship))
            else:
                excluded_pairs.append({
                    "original_document": original.get("filename"),
                    "revision_document": revision.get("filename"),
                    "relationship": relationship["relationship_status"],
                    "reason": (
                        "Automatic comparison was not performed because a "
                        "shared tender reference could not be established."
                    ),
                })

        if matching_originals:
            source_documents = [item[0] for item in matching_originals]
            matching_references = sorted({
                reference
                for _, relationship in matching_originals
                for reference in relationship.get("matching_references", [])
            })
            combined_relationship = {
                "relationship_status": "Confirmed revision relationship",
                "confidence": "Reference match across tender-pack sources",
                "matching_references": matching_references,
                "original_references": sorted({
                    reference
                    for _, relationship in matching_originals
                    for reference in relationship.get("original_references", [])
                }),
                "revision_references": extract_document_references(revision),
                "comparison_allowed": True,
            }
            revision_reports.append(
                build_revision_report(
                    source_documents[0],
                    revision,
                    combined_relationship,
                    original_documents=source_documents
                )
            )
        elif mismatched_originals:
            for original, relationship in mismatched_originals:
                revision_reports.append({
                    "original_document": original.get("filename"),
                    "revision_document": revision.get("filename"),
                    "relationship": relationship,
                    "revision_authority": "Not established",
                    "comparison_skipped": True,
                    "skip_reason": (
                        "Original and revision documents contain different "
                        "tender reference numbers."
                    ),
                    "total_changes": 0,
                    "total_unchanged": 0,
                    "total_added": 0,
                    "total_removed": 0,
                    "total_not_found_in_revision": 0,
                    "total_review_required": 0,
                    "changes": [],
                })
        else:
            excluded_pairs.append({
                "original_document": None,
                "revision_document": revision.get("filename"),
                "relationship": "Insufficient reference evidence",
                "reason": "No original tender source with a matching reference was found."
            })

    return {
        "total_documents": len(processed_documents),
        "revision_candidates": len(revision_candidates),
        "original_or_other_documents": len(original_candidates),
        "excluded_annexures": len(excluded_annexures),
        "annexure_documents": [
            document.get("filename") for document in excluded_annexures
        ],
        "vendor_submission_documents": [
            document.get("filename") for document in vendor_documents
        ],
        "documents": document_reports,
        "total_revision_comparisons": len(revision_reports),
        "revision_reports": revision_reports,
        "total_excluded_pairs": len(excluded_pairs),
        "excluded_pairs": excluded_pairs,
    }
