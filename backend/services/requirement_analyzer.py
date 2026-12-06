
import re


PUMP_FIELDS = {
    "pump_type": ["pump type", "type of pump"],
    "flow_rate": ["flow rate", "rated flow", "rated capacity", "discharge capacity", "capacity"],
    "head": ["head", "rated head", "total dynamic head", "total head", "tdh"],
    "motor_power": ["motor power", "motor rating", "power rating"],
    "material": [
        "material",
        "construction material",
        "wetted parts"
    ],
    "speed": ["speed", "rated speed", "motor speed", "rpm"],
    "efficiency": ["efficiency"],
    "voltage": ["voltage"],
    "quantity": [
        "quantity", "qty", "no. of pumps",
        "no of pumps", "number of pumps"
    ],
    "working_quantity": ["working quantity", "working qty", "working pumps"],
    "standby_quantity": ["standby quantity", "standby qty", "standby pumps"],
    "total_quantity": ["total quantity", "total qty", "total pumps"],
    "mechanical_seal": ["mechanical seal", "mechanical seal details"],
    "pressure_rating": ["pressure rating", "flange rating"],
    "motor_enclosure": ["motor enclosure", "tefc"],
    "protection_class": ["protection class", "ip rating", "ip55", "ingress protection"],
    "insulation_class": ["insulation class"],
    "noise_level": ["noise level", "maximum noise", "max noise"],
    "shaft_material": ["shaft material"],
    "fasteners_material": ["fasteners material", "fastener material", "fasteners"],
    "casing_material": ["casing material"],
    "impeller_material": ["impeller material"],
    "sealing_type": ["sealing arrangement", "shaft sealing arrangement", "seal arrangement"],
    "motor_type": ["motor type", "type of pump motor"]
}


BIDDING_KEYWORDS = [
    "experience", "gst", "emd", "earnest money",
    "security deposit", "technical documents",
    "registration", "payment", "delivery", "penalty",
    "deadline", "completion period", "warranty",
    "eligibility", "qualification", "performance guarantee",
    "bid validity", "liquidated damages", "performance security",
    "critical", "routine", "purchaser may inspect",
    "inspection does not relieve", "taxes:"
]


PUMP_TYPE_NAMES = {
    "centrifugal pump", "submersible pump", "slurry pump",
    "reciprocating pump", "rotary pump", "diaphragm pump",
    "gear pump", "screw pump", "piston pump", "jet pump",
    "vertical turbine pump", "horizontal centrifugal pump",
    "multistage pump", "axial flow pump", "mixed flow pump",
    "jockey pump", "horizontal centrifugal"
}



def is_unstated_placeholder(value):
    """Return True for explicit placeholders that must not count as extracted values."""
    normalized = re.sub(r"[\s\-\u2013\u2014]+", " ", str(value or "")).strip().lower()
    return normalized in {
        "", "not stated", "not specified", "not provided",
        "not applicable", "n/a", "na", "none", "nil", "to be confirmed",
        "not mentioned", "unspecified"
    }


def normalize_field_name(name):
    name = str(name).strip().lower()

    for field, keywords in PUMP_FIELDS.items():
        if name == field or name in keywords:
            return field

    return None


def normalize_pump_identity(pump_id):
    """Normalize numbered pump tags across PDF and Excel sources."""

    if not pump_id:
        return None

    value = re.sub(r"\s+", " ", str(pump_id)).strip()

    match = re.fullmatch(
        r"Pump\s+([A-Z]?\d+|[A-Z])",
        value,
        re.IGNORECASE
    )

    if match:
        return f"P-{match.group(1).upper()}"

    tag_match = re.search(
        r"\bP\s*[-_]\s*(\d{1,4})\b",
        value,
        re.IGNORECASE
    )

    if tag_match:
        return f"P-{int(tag_match.group(1)):03d}"

    return value


def prepare_logical_lines(lines):
    """
    Join PDF lines that were wrapped during text extraction.
    """

    logical_lines = []

    for raw_line in lines:

        line = re.sub(r"\s+", " ", str(raw_line)).strip()

        if not line:
            continue

        if not logical_lines:
            logical_lines.append(line)
            continue

        previous = logical_lines[-1]

        # Do not merge a new numbered section heading.
        if re.match(r"^\d+\.\s+", line):
            logical_lines.append(line)
            continue

        # Join a pump tag and its wrapped descriptive name.
        has_pump_tag = re.search(
            r"\bP\s*[-_]\s*\d{1,4}\b",
            previous,
            re.IGNORECASE
        )

        is_pump_description = (
            re.search(r"\bpumps?\b", line, re.IGNORECASE)
            and ":" not in line
        )

        if has_pump_tag and is_pump_description:
            logical_lines[-1] = previous + " " + line
            continue

        # Join split technical labels.
        split_label = (
            re.search(
                r"\b(?:Total|Motor|Flow|Discharge|Pump)$",
                previous,
                re.IGNORECASE
            )
            and re.match(
                r"^(?:Head|Power|Rate|Capacity|Type)\s*:",
                line,
                re.IGNORECASE
            )
        )

        if split_label:
            logical_lines[-1] = previous + " " + line
            continue

        # Join a wrapped word when the previous line is incomplete.
        wrapped_word = (
            not re.search(r"[.!?;:]$", previous)
            and line[0].islower()
        )

        if wrapped_word:
            logical_lines[-1] = previous + " " + line
            continue

        logical_lines.append(line)

    return logical_lines


def detect_pump_heading(line):
    """Detect pump headings and prioritize explicit pump tags."""

    line = re.sub(r"\s+", " ", line).strip()

    if not line:
        return None

    excluded_starts = (
        "pump type",
        "type of pump",
        "pump capacity",
        "pump specification",
        "pump specifications",
        "pump details",
        "pump requirement",
        "pump requirements",
    )

    if line.lower().startswith(excluded_starts):
        return None

    # Explicit pump tag takes priority.
    tag_patterns = [
        r"\bP\s*[-_]\s*(\d{1,4})\b",
        r"\bPump\s+(?:No\.?|Number)?\s*[-:#]?\s*(\d{1,4})\b",
    ]

    for pattern in tag_patterns:

        match = re.search(pattern, line, re.IGNORECASE)

        if match:
            return f"P-{int(match.group(1)):03d}"

    if ":" in line:
        return None

    heading = line.strip().rstrip(":").strip()

    named_pattern = (
        r"^(?P<name>.+?\bpumps?)"
        r"(?:\s*\((?P<details>[^)]{1,30})\))?"
        r"(?:\s*[-–—]\s*\d+\s*(?:nos?\.?|numbers?)?)?$"
    )

    match = re.match(named_pattern, heading, re.IGNORECASE)

    if not match:
        return None

    pump_name = match.group("name").strip()

    if pump_name.lower() in PUMP_TYPE_NAMES:
        return None

    if pump_name.lower() in ["pump", "pumps"]:
        return None

    details = match.group("details")

    if details:

        detail_match = re.search(
            r"\bP\s*[-_]\s*(\d{1,4})\b",
            details,
            re.IGNORECASE
        )

        if detail_match:
            return f"P-{int(detail_match.group(1)):03d}"

    return pump_name.title()


def extract_heading_quantity(line):

    pattern = (
        r"(?:[-–—]\s*|\(\s*)"
        r"(\d+)\s*"
        r"(nos?\.?|numbers?|units?)"
        r"\s*\)?\s*$"
    )

    match = re.search(pattern, line.strip(), re.IGNORECASE)

    if match:
        return f"{match.group(1)} {match.group(2)}"

    return None


def extract_quantity_details(line):
    """Extract explicitly stated pump quantities."""

    results = []

    combined_pattern = (
        r"(\d+)\s*(?:nos?\.?|numbers?|units?)?\s*"
        r"working\s*\+\s*"
        r"(\d+)\s*(?:nos?\.?|numbers?|units?)?\s*"
        r"standby"
    )

    match = re.search(combined_pattern, line, re.IGNORECASE)

    if match:

        results.append({
            "field": "working_quantity",
            "value": match.group(1)
        })

        results.append({
            "field": "standby_quantity",
            "value": match.group(2)
        })

        return results

    patterns = [
        (
            r"(\d+)\s*(?:nos?\.?|numbers?|units?)?\s*"
            r"(?:of\s+)?standby\s+pumps?",
            "standby_quantity"
        ),
        (
            r"standby\s+pumps?\s*[:\-]\s*(\d+)",
            "standby_quantity"
        ),
        (
            r"(\d+)\s*(?:nos?\.?|numbers?|units?)?\s*"
            r"(?:of\s+)?working\s+pumps?",
            "working_quantity"
        ),
        (
            r"working\s+pumps?\s*[:\-]\s*(\d+)",
            "working_quantity"
        ),
        (
            r"total\s+(?:quantity|qty)\s*[:\-]?\s*(\d+)",
            "total_quantity"
        ),
        (
            r"total\s+no\.?\s+of\s+pumps?\s*[:\-]?\s*(\d+)",
            "total_quantity"
        ),
        (
            r"total\s+pumps?\s*[:\-]\s*(\d+)",
            "total_quantity"
        )
    ]

    for pattern, field in patterns:

        match = re.search(pattern, line, re.IGNORECASE)

        if match:

            results.append({
                "field": field,
                "value": match.group(1)
            })

            return results

    general_pattern = (
        r"^\s*(?:quantity|qty|no\.?\s*of\s*pumps?|"
        r"number\s+of\s+pumps?)\s*[:\-]\s*"
        r"(\d+(?:\.\d+)?)\s*(.*)$"
    )

    match = re.search(general_pattern, line, re.IGNORECASE)

    if match:

        value = match.group(1)
        unit = match.group(2).strip()

        if unit:
            value = f"{value} {unit}"

        results.append({
            "field": "quantity",
            "value": value
        })

    return results


def extract_field_value(line, keywords):

    for keyword in keywords:

        pattern = (
            r"^\s*" + re.escape(keyword)
            + r"\s*[:\-]\s*(.+)$"
        )

        match = re.search(pattern, line, re.IGNORECASE)

        if match:
            return match.group(1).strip()

    return None


def extract_all_field_values(line):
    """
    Extract multiple labelled technical fields from one line.

    Supports:
    Capacity: 150 m3/hr.
    Total Head: 60 m.
    Motor Power: 30 kW.

    Also supports:
    Total Head remains 60 m.
    Motor Power remains 30 kW.
    """

    aliases = []

    for field, keywords in PUMP_FIELDS.items():

        if field in (
            "quantity",
            "working_quantity",
            "standby_quantity",
            "total_quantity"
        ):
            continue

        for keyword in keywords:
            aliases.append((keyword, field))

    aliases.sort(key=lambda item: len(item[0]), reverse=True)

    label_pattern = "|".join(
        re.escape(alias) for alias, _ in aliases
    )

    # Accept either a colon/dash or explicit unchanged wording.
    separator_pattern = (
        r"(?:\s*[:\-]\s*"
        r"|\s+(?:(?:remains|remain)(?:\s+at)?"
        r"|is\s+unchanged(?:\s+at)?"
        r"|unchanged(?:\s+at)?)\s+)"
    )

    matches = list(re.finditer(
        r"(?i)(?<![A-Za-z0-9_])("
        + label_pattern
        + r")"
        + separator_pattern,
        line
    ))

    results = []

    for index, match in enumerate(matches):

        label = match.group(1).strip().lower()

        field = next(
            (
                field_name
                for alias, field_name in aliases
                if alias == label
            ),
            None
        )

        if not field:
            continue

        value_start = match.end()

        value_end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(line)
        )

        value = line[value_start:value_end].strip()

        # Stop before a following sentence.
        value = re.split(
            r"\.\s+(?=[A-Z])",
            value,
            maxsplit=1
        )[0]

        value = value.strip(" .;,:\t-–—")

        if value:

            results.append({
                "field": field,
                "value": value
            })

    return results



def split_bidding_condition_line(line):
    """
    Split a PDF/OCR line containing multiple independent commercial
    conditions while preserving each condition's original wording.
    """
    text = re.sub(r"\s+", " ", str(line)).strip()
    if not text:
        return []

    # First split at clear sentence boundaries.
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)

    # Also split combined revision clauses when a new labelled
    # commercial requirement begins in the same sentence.
    label_pattern = (
        r"(?=\s+(?:"
        r"earnest money deposit|bid security(?:\s*\(emd\))?|"
        r"emd|tender fee|delivery period|delivery schedule|"
        r"bid submission deadline|submission deadline|"
        r"liquidated damages|payment terms|payment|warranty"
        r")\s*(?::|[-–—]|\bis\b|\bare\b|\bshall\b|\bmust\b|\bwas\b|\bwill\b))"
    )

    split_parts = []
    for part in parts:
        split_parts.extend(
            re.split(label_pattern, part, flags=re.IGNORECASE)
        )

    return [
        item.strip(" \t\r\n.;")
        for item in split_parts
        if item and item.strip(" \t\r\n.;")
    ]


def convert_excel_records(records):
    """Support list-based and dictionary-based Excel records."""

    if isinstance(records, dict):

        converted_records = []

        for key, value in records.items():

            converted_records.append({
                "field": key,
                "value": value,
                "sheet_name": None,
                "row_number": None,
                "pump_name": None,
                "column_name": None
            })

        return converted_records

    if isinstance(records, list):
        return records

    return []



# Labels commonly found in tabular pump schedules where the label and value
# are separated by spaces rather than a colon.
TABLE_FIELD_PATTERNS = [
    ("flow_rate", r"\brated\s+capacity\b|\bdischarge\s+capacity\b"),
    ("head", r"\btotal\s+dynamic\s+head\b|\btotal\s+head\b"),
    ("speed", r"\brated\s+speed\b|\bspeed\b"),
    ("pump_type", r"\btype\s+of\s+pump\b|^\s*type\s*$"),
    ("motor_type", r"\btype\s+of\s+pump\s+motor\b|\bmotor\s+type\b"),
    ("motor_enclosure", r"\bdrive\b|\bmotor\s+enclosure\b"),
    ("protection_class", r"\bip\s*\d{2,3}[a-z]?\b"),
    ("casing_material", r"\bcasing\b"),
    ("impeller_material", r"\bimpeller\b"),
    ("shaft_material", r"\bshaft\b"),
    ("sealing_type", r"\bshaft\s+sealing\s+arrangement\b|\btype\s+of\s+gland\s+lubrication\s+and\s+sealing\b"),
]

def extract_table_field_values(line):
    """Extract technical values from label/value rows in tender tables."""
    text = re.sub(r"\s+", " ", str(line)).strip()
    if not text:
        return []
    results = []
    # Remove common alphabetic/numbered row markers (e.g. 'a)', '2.0').
    cleaned = re.sub(r"^\s*(?:[a-z]\)|\d+(?:\.\d+)*\s*)\s*", "", text, flags=re.I)
    for field, pattern in TABLE_FIELD_PATTERNS:
        match = re.search(pattern, cleaned, re.I)
        if not match:
            continue
        value = cleaned[match.end():].strip(" :.-–—\t")
        # Ignore headings without a value; the caller handles wrapped rows.
        if value:
            value = re.sub(r"\s+", " ", value).strip()
            if field == "casing_material" and value.lower().startswith("type"):
                continue
            if field == "impeller_material" and value.lower().startswith("type"):
                continue
            if value.upper() not in {"N/A", "NA", "."}:
                results.append({"field": field, "value": value})
    # Drive line in BPCL schedule: 'Electric Motor TEFC, IP55'.
    drive = re.search(r"\bElectric\s+Motor\s+(.+)$", cleaned, re.I)
    if drive:
        results.append({"field": "motor_enclosure", "value": drive.group(1).strip(" .")})
        ip = re.search(r"\bIP\s*[-]?\d{2,3}[A-Z]?\b", drive.group(1), re.I)
        if ip:
            results.append({"field": "protection_class", "value": ip.group(0)})
    return results



def extract_annexure_natural_language_requirements(document):
    """
    Extract shared and pump-specific narrative clauses from technical annexures.
    Shared requirements remain unassigned; pump-specific values are attached
    only when an explicit pump tag appears in the clause.
    """
    filename = document.get("filename", "Unknown")
    pages = document.get("pages", []) or []
    full_text = "\n".join(page.get("extracted_text", "") or "" for page in pages)
    if not full_text:
        full_text = document.get("extracted_text", "") or ""

    if not re.search(
        r"\bannexure\b|\badditional technical requirements\b|\btechnical requirements\b",
        full_text,
        re.I
    ):
        return []

    results = []

    def add(field, value, pump_id, page_number, method="annexure-narrative"):
        value = re.sub(r"\s+", " ", str(value or "")).strip(" .;,:")
        if not value or re.match(r"^(?:not stated|n/?a|not applicable)$", value, re.I):
            return
        key = (field, value.casefold(), pump_id, page_number)
        if any(
            (r["field"], r["value"].casefold(), r["pump_id"], r["page_number"]) == key
            for r in results
        ):
            return
        results.append({
            "field": field,
            "value": value,
            "pump_id": pump_id,
            "source": filename,
            "page_number": page_number,
            "extraction_method": method,
            "sheet_name": None,
            "row_number": None,
            "column_name": None
        })

    field_label_map = {
        "motor enclosure": "motor_enclosure",
        "enclosure": "motor_enclosure",
        "ingress protection": "protection_class",
        "protection class": "protection_class",
        "ip rating": "protection_class",
        "insulation class": "insulation_class",
        "maximum noise": "noise_level",
        "max noise": "noise_level",
        "noise level": "noise_level",
    }

    for page in pages or [{"page_number": None, "extracted_text": full_text}]:
        page_number = page.get("page_number")
        text = re.sub(r"[ \t]+", " ", page.get("extracted_text", "") or "")
        if not text.strip():
            continue

        # Read two-column PDF tables that PyMuPDF has flattened into label/value lines.
        lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]
        shared_scope = bool(re.search(
            r"\b(?:all pumps|common requirements|requirements applying to)\b",
            text, re.I
        ))
        if shared_scope:
            for index, line in enumerate(lines[:-1]):
                normalized_label = line.strip(" :").lower()
                field = field_label_map.get(normalized_label)
                if not field:
                    continue
                value = lines[index + 1].strip(" :")
                if field == "noise_level" and not re.search(r"(?:dba|db\s*\(a\))", value, re.I):
                    continue
                if field == "motor_enclosure" and "tefc" not in value.lower():
                    continue
                if field == "protection_class":
                    ip = re.search(r"\bIP\s*[-]?\s*\d{2,3}[A-Z]?\b", value, re.I)
                    if ip:
                        value = ip.group(0).upper().replace(" ", "")
                add(field, value, None, page_number, "annexure-shared-table")

        # Parse explicit pump-tagged clauses, e.g.:
        # P-101: Casing material: ... Impeller material: ...
        pump_matches = list(re.finditer(
            r"\bP\s*[-_ ]?\s*(\d{1,4})\s*:",
            text,
            re.I
        ))
        for index, match in enumerate(pump_matches):
            pump_id = f"P-{int(match.group(1)):03d}"
            start = match.end()
            end = pump_matches[index + 1].start() if index + 1 < len(pump_matches) else len(text)
            clause = text[start:end]
            for item in extract_all_field_values(clause):
                field = item["field"]
                value = item["value"]
                if field == "mechanical_seal":
                    # A seal arrangement is a distinct requirement from seal details.
                    add("sealing_type", value, pump_id, page_number)
                    if "mechanical seal" in value.lower():
                        add("mechanical_seal", value, pump_id, page_number)
                else:
                    add(field, value, pump_id, page_number)

            # Narrative component wording without a colon is also supported.
            m = re.search(r"\b(stainless\s+steel|SS\s*\d{3})\s+shaft\b", clause, re.I)
            if m:
                add("shaft_material", m.group(1), pump_id, page_number)
            m = re.search(r"\b(corrosion[- ]resistant|SS\s*\d{3})\s+fasteners\b", clause, re.I)
            if m:
                add("fasteners_material", m.group(1), pump_id, page_number)

    return results


def extract_pdf_table_requirements(document, filename, document_method):
    """Convert native PDF tables into source-traceable pump requirement records."""
    records = []
    for table_info in document.get("tables", []) or []:
        rows = table_info.get("rows", [])
        if not rows or len(rows) < 2:
            continue

        headers = [
            re.sub(r"\s+", " ", str(value or "")).strip().lower()
            for value in rows[0]
        ]
        pump_col = next(
            (i for i, header in enumerate(headers)
             if header in {"pump tag", "pump", "pump name", "equipment tag", "tag no", "tag number"}),
            None
        )
        if pump_col is None:
            continue

        field_columns = {}
        for index, header in enumerate(headers):
            field = normalize_field_name(header)
            if field:
                if field == "total_quantity":
                    field = "quantity"
                field_columns[index] = field
        if not field_columns:
            continue

        for row_index, row in enumerate(rows[1:], start=2):
            if pump_col >= len(row):
                continue
            pump_value = row[pump_col]
            if pump_value is None or not str(pump_value).strip():
                continue
            pump_id = normalize_pump_identity(str(pump_value))
            for column_index, field in field_columns.items():
                if column_index >= len(row):
                    continue
                value = row[column_index]
                if value is None or not str(value).strip() or is_unstated_placeholder(value):
                    continue
                records.append({
                    "field": field,
                    "value": str(value).strip(),
                    "pump_id": pump_id,
                    "source": filename,
                    "page_number": table_info.get("page_number"),
                    "extraction_method": table_info.get("extraction_method", "PDF table extraction"),
                    "sheet_name": None,
                    "row_number": row_index,
                    "column_name": headers[column_index]
                })
    return records


def extract_vendor_deviation_records(document):
    """
    Extract bidder-proposed technical values separately from purchaser
    requirements so they can be flagged for review, not treated as approved specs.
    """
    filename = document.get("filename", "Unknown")
    text = document.get("extracted_text", "") or ""
    pages = document.get("pages", []) or []
    sections = pages if pages else [{"page_number": None, "extracted_text": text}]
    results = []

    aliases = {
        "efficiency": r"(?:guaranteed\s+)?efficiency",
        "noise_level": r"(?:maximum|max(?:imum)?\s+)?noise\s+level",
        "motor_power": r"motor\s+(?:power|rating)",
        "flow_rate": r"(?:flow\s+rate|rated\s+flow|capacity)",
        "head": r"(?:total\s+)?(?:dynamic\s+)?head",
        "voltage": r"voltage",
    }

    for section in sections:
        page_text = section.get("extracted_text", "") or ""
        for line in prepare_logical_lines(page_text.splitlines()):
            pump_match = re.search(r"\bP\s*[-_ ]?\s*(\d{1,4})\b", line, re.I)
            if not pump_match:
                continue
            if not re.search(r"\b(?:bidder|vendor|supplier)\b.*\b(?:proposes?|offers?|deviates?|guarantees?)\b", line, re.I):
                continue

            pump_id = f"P-{int(pump_match.group(1)):03d}"
            for field, alias_pattern in aliases.items():
                pattern = (
                    r"\b" + alias_pattern +
                    r"\b\s+(?:of\s+|at\s+|is\s+)?"
                    r"(\d+(?:\.\d+)?\s*(?:%|dB\s*\(A\)|dBA|m3\s*/?\s*hr|m³\s*/?\s*hr|kW|HP|V|volts?)?)"
                )
                match = re.search(pattern, line, re.I)
                if not match:
                    continue
                value = re.sub(r"\s+", " ", match.group(1)).strip()
                results.append({
                    "field": field,
                    "value": value,
                    "pump_id": pump_id,
                    "source": filename,
                    "page_number": section.get("page_number"),
                    "extraction_method": "Narrative vendor-deviation pattern",
                    "record_role": "vendor_deviation",
                    "sheet_name": None,
                    "row_number": None,
                    "column_name": None
                })
    return results


def analyze_document(document):

    filename = document.get("filename", "Unknown")
    extracted_text = document.get("extracted_text", "")
    structured_data = document.get("structured_data")

    document_method = document.get(
        "extraction_method",
        "Unknown"
    )

    requirements = []
    bidding_conditions = []
    procurement_line_items = []
    vendor_deviations = []

    # ==================================
    # EXCEL STRUCTURED DATA ANALYSIS
    # ==================================

    if structured_data:

        excel_requirements = convert_excel_records(
            structured_data.get("pump_requirements", [])
        )

        for record in excel_requirements:

            field = normalize_field_name(record.get("field"))
            value = record.get("value")
            pump_name = record.get("pump_name")

            if field and value is not None and not is_unstated_placeholder(value):

                requirements.append({
                    "field": field,
                    "value": str(value),
                    "pump_id": normalize_pump_identity(pump_name),
                    "source": filename,
                    "page_number": None,
                    "extraction_method": document_method,
                    "sheet_name": record.get("sheet_name"),
                    "row_number": record.get("row_number"),
                    "column_name": record.get("column_name")
                })

        excel_conditions = convert_excel_records(
            structured_data.get("bidding_conditions", [])
        )

        for record in excel_conditions:

            value = record.get("value")

            if value is None:
                continue

            field_name = record.get("field", "")
            condition = record.get("condition")

            if not condition:
                condition = f"{field_name}: {value}"

            bidding_conditions.append({
                "condition": condition,
                "source": filename,
                "page_number": None,
                "extraction_method": document_method,
                "sheet_name": record.get("sheet_name"),
                "row_number": record.get("row_number")
            })

        for item in structured_data.get("procurement_line_items", []) or []:
            procurement_line_items.append({
                **item,
                "source": filename,
                "extraction_method": item.get("extraction_method", "Pandas/Excel")
            })

    # ==================================
    # PDF / IMAGE TEXT ANALYSIS
    # ==================================

    else:

        # Native PDF table extraction preserves row/column association.
        requirements.extend(
            extract_pdf_table_requirements(
                document, filename, document_method
            )
        )

        pages = document.get("pages", [])

        text_sections = pages if pages else [{
            "page_number": None,
            "extracted_text": extracted_text,
            "extraction_method": document_method
        }]

        current_pump = None
        pending_pump_tag = None

        for section in text_sections:

            page_number = section.get("page_number")

            extraction_method = section.get(
                "extraction_method",
                document_method
            )

            page_text = section.get("extracted_text", "")
            lines = page_text.splitlines()

            pending_table_field = None
            for line in prepare_logical_lines(lines):

                line = re.sub(r"\s+", " ", line).strip()

                if not line:
                    continue

                # Handle table rows where the label and its value are split
                # across consecutive extracted PDF lines.
                standalone_labels = [
                    ("flow_rate", r"^(?:[a-z]\)\s*)?rated capacity$"),
                    ("head", r"^(?:[a-z]\)\s*)?total dynamic head$"),
                    ("speed", r"^(?:[a-z]\)\s*)?rated speed$"),
                    ("pump_type", r"^(?:[a-z]\)\s*)?type$"),
                    ("casing_material", r"^(?:[a-z]\)\s*)?casing$"),
                    ("impeller_material", r"^(?:[a-z]\)\s*)?impeller$"),
                    ("shaft_material", r"^(?:[a-z]\)\s*)?shaft$"),
                    ("sealing_type", r"^(?:[a-z]\)\s*)?shaft sealing arrangement$"),
                ]
                matched_label = next((field for field, pattern in standalone_labels
                                      if re.match(pattern, line, re.I)), None)
                if matched_label:
                    pending_table_field = matched_label
                    continue
                if pending_table_field:
                    if not re.match(r"^(?:[a-z]\)|\d+(?:\.\d+)*\s)", line, re.I):
                        requirements.append({
                            "field": pending_table_field,
                            "value": line.strip(),
                            "pump_id": current_pump,
                            "source": filename,
                            "page_number": page_number,
                            "extraction_method": extraction_method,
                            "sheet_name": None,
                            "row_number": None
                        })
                        pending_table_field = None
                        continue
                    pending_table_field = None

                # BPCL-style tender schedules may describe one pump family
                # without P-101/P-102 tags. Use a clearly labelled group rather
                # than dropping all technical requirements as unassigned.
                if current_pump is None and re.search(r"\bJOCKEY\s+PUMPS?\b", extracted_text, re.I):
                    if re.search(r"\b(?:PUMP PERFORMANCE|DESIGN AND CONSTRUCTION|MATERIAL OF CONSTRUCTION)\b", line, re.I):
                        current_pump = "Jockey Pump"

                # Detect a standalone pump tag.
                tag_match = re.match(
                    r"^(P\s*[-_]\s*\d{1,4}|Pump\s+\d{1,4})$",
                    line,
                    re.IGNORECASE
                )

                if tag_match:

                    pending_pump_tag = normalize_pump_identity(
                        tag_match.group(1)
                    )

                    current_pump = pending_pump_tag
                    continue

                detected_pump = detect_pump_heading(line)

                if detected_pump:

                    explicit_tag = re.search(
                        r"\bP\s*[-_]\s*(\d{1,4})\b|\bPump\s+(\d{1,4})\b",
                        line,
                        re.IGNORECASE
                    )

                    if explicit_tag:

                        number = (
                            explicit_tag.group(1)
                            or explicit_tag.group(2)
                        )

                        current_pump = f"P-{int(number):03d}"

                    elif pending_pump_tag:

                        current_pump = pending_pump_tag

                    else:

                        # Do not replace an explicit pump ID with
                        # a descriptive continuation line.
                        if (
                            current_pump
                            and current_pump.startswith("P-")
                        ):
                            continue

                        current_pump = normalize_pump_identity(
                            detected_pump
                        )

                    pending_pump_tag = None

                    heading_quantity = extract_heading_quantity(line)

                    if heading_quantity:

                        requirements.append({
                            "field": "quantity",
                            "value": heading_quantity,
                            "pump_id": current_pump,
                            "source": filename,
                            "page_number": page_number,
                            "extraction_method": extraction_method,
                            "sheet_name": None,
                            "row_number": None
                        })

                    continue

                quantity_details = extract_quantity_details(line)

                for item in quantity_details:

                    field = item["field"]

                    pump_id = (
                        None
                        if field == "total_quantity"
                        else current_pump
                    )

                    requirements.append({
                        "field": field,
                        "value": item["value"],
                        "pump_id": pump_id,
                        "source": filename,
                        "page_number": page_number,
                        "extraction_method": extraction_method,
                        "sheet_name": None,
                        "row_number": None
                    })

                for item in extract_all_field_values(line):

                    field = item["field"]
                    value = item["value"]
                    if is_unstated_placeholder(value):
                        continue

                    if (
                        field == "mechanical_seal"
                        and "not applicable" in value.lower()
                        and "gland packing" in value.lower()
                    ):
                        field = "sealing_type"
                        value = "Gland packing"

                    requirements.append({
                        "field": field,
                        "value": value,
                        "pump_id": current_pump,
                        "source": filename,
                        "page_number": page_number,
                        "extraction_method": extraction_method,
                        "sheet_name": None,
                        "row_number": None
                    })

                # Split lines that contain multiple independent
                # commercial conditions before adding them to the report.
                condition_parts = split_bidding_condition_line(line)

                for condition_part in condition_parts:
                    if (
                        any(
                            keyword.lower() in condition_part.lower()
                            for keyword in BIDDING_KEYWORDS
                        )
                        or re.match(r"^(?:inspection|taxes)\s*:", condition_part, re.I)
                        or re.match(r"^all\s+deviations\b", condition_part, re.I)
                    ):
                        bidding_conditions.append({
                            "condition": condition_part,
                            "source": filename,
                            "page_number": page_number,
                            "extraction_method": extraction_method,
                            "sheet_name": None,
                            "row_number": None
                        })

    # Extract explicit narrative technical clauses from annexures.
    requirements.extend(extract_annexure_natural_language_requirements(document))

    # Vendor proposals are kept separate from purchaser requirements.
    vendor_deviations.extend(extract_vendor_deviation_records(document))

    # Add conservative BPCL Jockey Pump technical datasheet extraction.
    # The selected capacity is not guessed when the tender lists alternatives.
    requirements.extend(extract_bpcl_jockey_requirements(document))

    # Remove exact duplicate records produced by overlapping label and
    # narrative extraction paths, while retaining distinct source locations.
    deduplicated_requirements = []
    seen_requirement_records = set()
    for record in requirements:
        key = (
            record.get("field"),
            str(record.get("value", "")).strip().casefold(),
            record.get("pump_id"),
            record.get("source"),
            record.get("page_number"),
            record.get("sheet_name"),
            record.get("row_number")
        )
        if key in seen_requirement_records:
            continue
        seen_requirement_records.add(key)
        deduplicated_requirements.append(record)
    requirements = deduplicated_requirements

    # Procurement line items are kept separate from pump specifications so
    # each delivery entry does not become a duplicate pump design.
    procurement_line_items.extend(
        extract_bpcl_procurement_line_items(document)
    )

    return {
        "source_document": filename,
        "pump_requirements": requirements,
        "bidding_conditions": bidding_conditions,
        "procurement_line_items": procurement_line_items,
        "vendor_deviations": vendor_deviations
    }



def extract_bpcl_jockey_requirements(document):
    """Conservative parser for BPCL-style Jockey Pump technical data sheets."""
    full_text = document.get("extracted_text", "") or "\n".join(
        page.get("extracted_text", "") for page in document.get("pages", [])
    )
    if not re.search(r"\bDATA SHEET FOR JOCKEY PUMPS\b", full_text, re.I):
        return []
    filename = document.get("filename", "Unknown")
    page_texts = document.get("pages", [])
    def page_for(pattern):
        for page in page_texts:
            if re.search(pattern, page.get("extracted_text", ""), re.I):
                return page.get("page_number")
        return None
    specs = [
        ("flow_rate", r"10/20/30/40/50/60/80/100\s*M3/Hr\s*\(User\s*toSpecify\)", "10/20/30/40/50/60/80/100 m³/hr (user to specify)"),
        ("head", r"Total\s+dynamic\s+head\s+110\s*MWC", "110 MWC"),
        ("speed", r"Rated\s+speed\s+1500\s*RPM", "1500 RPM"),
        ("pump_type", r"Horizontal\s+centrifugal", "Horizontal centrifugal"),
        ("motor_enclosure", r"Electric\s+Motor\s+TEFC\s*,?\s*IP55", "TEFC"),
        ("protection_class", r"Electric\s+Motor\s+TEFC\s*,?\s*IP55", "IP55"),
        ("sealing_type", r"Shaft\s+sealing\s+arrangement\s+Gland\s+Packing", "Gland Packing"),
        ("motor_type", r"Type\s+of\s+pump\s+motor\s+Squirrel\s+cage\s+induction\s+motor", "Squirrel cage induction motor suitable for intermittent operation (S4 duty)"),
        ("casing_material", r"a\)\s*Casing\s+CI\s+IS:210\s+FG\s+260", "CI IS:210 FG 260"),
        ("impeller_material", r"d\)\s*Impeller\s+Phospher\s+Bronze\s+to\s+IS:28\s+Gr\.2", "Phosphor Bronze to IS:28 Gr.2"),
        ("shaft_material", r"g\)\s*Shaft\s+SS316", "SS316"),
    ]
    results = []
    for field, pattern, value in specs:
        match = re.search(pattern, full_text, re.I)
        if match:
            results.append({
                "field": field, "value": value, "pump_id": "Jockey Pump",
                "source": filename, "page_number": page_for(pattern),
                "extraction_method": "PyMuPDF/table-pattern", "sheet_name": None,
                "row_number": None, "column_name": None
            })
    return results


def extract_bpcl_procurement_line_items(document):
    """Extract item code, description, capacity, quantity and delivery location
    from BPCL price-bid line-item pages. Returns an empty list for other layouts.
    """
    filename = document.get("filename", "Unknown")
    pages = document.get("pages", [])
    results = []

    def read_label_value(text, label_pattern, stop_pattern=None):
        pattern = label_pattern + r"\s*\n\s*(.+?)"
        if stop_pattern:
            pattern += r"(?=\n\s*(?:" + stop_pattern + r"))"
        else:
            pattern += r"(?=\n|$)"
        match = re.search(pattern, text, re.I | re.S)
        if not match:
            return None
        return re.sub(r"\s+", " ", match.group(1)).strip(" .\t\r\n")

    for page in pages:
        text = page.get("extracted_text", "") or ""
        required_labels = (
            r"Item\s+Code", r"Item\s+Description",
            r"Quantity\s+Required", r"Delivery\s+Address\s*/\s*Plant"
        )
        if not all(re.search(label, text, re.I) for label in required_labels):
            continue

        item_code = read_label_value(text, r"Item\s+Code")
        description = read_label_value(
            text, r"Item\s+Description", r"Quantity\s+Required"
        )
        quantity_text = read_label_value(
            text, r"Quantity\s+Required", r"Delivery\s+Address\s*/\s*Plant"
        )
        location = read_label_value(
            text, r"Delivery\s+Address\s*/\s*Plant",
            r"Unit\s+of\s+Mesurement|Unit\s+of\s+Measurement|Basic\s+cost"
        )

        if not all((item_code, description, quantity_text, location)):
            continue

        quantity_match = re.search(r"\d+(?:\.\d+)?", quantity_text)
        capacity_match = re.search(
            r"CAP\s*:\s*(\d+(?:\.\d+)?)\s*M3\s*/?\s*HR",
            description, re.I
        )
        if not quantity_match:
            continue

        quantity_number = float(quantity_match.group())
        quantity = int(quantity_number) if quantity_number.is_integer() else quantity_number
        capacity = float(capacity_match.group(1)) if capacity_match else None

        results.append({
            "item_code": item_code,
            "item_description": description,
            "capacity_m3_per_hr": capacity,
            "quantity_required": quantity,
            "delivery_location": location,
            "source": filename,
            "page_number": page.get("page_number"),
            "extraction_method": page.get("extraction_method", "PyMuPDF/label-value")
        })

    return results

def analyze_tender_pack(tender_context):

    all_requirements = []
    all_conditions = []
    all_procurement_line_items = []
    all_vendor_deviations = []

    for document in tender_context["documents"]:

        result = analyze_document(document)

        all_requirements.extend(
            result["pump_requirements"]
        )

        all_conditions.extend(
            result["bidding_conditions"]
        )
        all_procurement_line_items.extend(
            result.get("procurement_line_items", [])
        )
        all_vendor_deviations.extend(
            result.get("vendor_deviations", [])
        )

    return {
        "total_requirements": len(all_requirements),
        "pump_requirements": all_requirements,
        "total_bidding_conditions": len(all_conditions),
        "bidding_conditions": all_conditions,
        "total_procurement_line_items": len(all_procurement_line_items),
        "total_procurement_quantity": sum(
            item.get("quantity_required", 0) or 0
            for item in all_procurement_line_items
        ),
        "procurement_line_items": all_procurement_line_items,
        "vendor_deviations": all_vendor_deviations
    }
