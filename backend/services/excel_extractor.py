
import pandas as pd
import re


# ==========================================
# TECHNICAL FIELD ALIASES
# ==========================================

PUMP_FIELD_ALIASES = {
    "pump_type": ["pump type", "type of pump"],
    "flow_rate": ["flow rate", "rated flow", "rated capacity", "discharge capacity", "capacity"],
    "head": ["head", "rated head", "total dynamic head", "total head", "tdh"],
    "motor_power": ["motor power", "motor rating", "power rating"],
    "material": ["material", "construction material"],
    "speed": ["speed", "rated speed", "motor speed", "rpm"],
    "efficiency": ["efficiency"],
    "voltage": ["voltage"],
    "quantity": ["quantity", "qty", "no. of pumps", "no of pumps", "number of pumps", "total qty"],
    "working_quantity": ["working quantity", "working qty", "working pumps"],
    "standby_quantity": ["standby quantity", "standby qty", "standby pumps"],
    "total_quantity": ["total quantity", "total qty", "total pumps"],
    "motor_type": ["motor type", "type of pump motor"],
    "casing_material": ["casing material", "casing"],
    "impeller_material": ["impeller material", "impeller"],
    "shaft_material": ["shaft material", "shaft"],
    "sealing_type": ["sealing arrangement", "shaft sealing arrangement", "seal arrangement"],
    "mechanical_seal": ["mechanical seal", "mechanical seal details"],
    "pressure_rating": ["pressure rating", "flange rating"],
    "motor_enclosure": ["motor enclosure", "enclosure", "tefc"],
    "protection_class": ["protection class", "ip rating", "ingress protection", "ip55"],
    "insulation_class": ["insulation class"],
    "noise_level": ["noise level", "maximum noise", "maximum noise level", "max noise"],
    "fasteners_material": ["fasteners material", "fastener material", "fasteners"]
}


# ==========================================
# HEADER LABELS
# ==========================================

HEADER_LABELS = [
    "field",
    "parameter",
    "requirement",
    "specification",
    "description",
    "particulars",
    "item description",
    "condition",
    "value"
]


PUMP_NAME_LABELS = [
    "pump name",
    "pump tag",
    "tag no",
    "tag number",
    "pump",
    "equipment name",
    "equipment",
    "item name",
    "description"
]


# ==========================================
# BIDDING CONDITION KEYWORDS
# ==========================================

BIDDING_KEYWORDS = [
    "experience",
    "eligibility",
    "qualification",
    "turnover",
    "registration",
    "gst",
    "pan",
    "emd",
    "earnest money",
    "security deposit",
    "bank guarantee",
    "tender fee",
    "warranty",
    "payment",
    "penalty",
    "delivery",
    "deadline",
    "submission",
    "documents",
    "manufacturer"
]


# ==========================================
# NORMALIZATION HELPERS
# ==========================================

def normalize_label(value):

    if pd.isna(value):
        return ""

    value = str(value).strip().lower()
    value = re.sub(r"[_\-]+", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def get_canonical_field(label):

    normalized = normalize_label(label)

    for canonical_field, aliases in PUMP_FIELD_ALIASES.items():

        if normalized in aliases:
            return canonical_field

    return None


def is_empty(value):

    if pd.isna(value):
        return True

    return str(value).strip() == ""


def is_pump_name_column(label):

    return normalize_label(label) in PUMP_NAME_LABELS


def is_bidding_field(label):

    normalized = normalize_label(label)

    return any(
        keyword in normalized
        for keyword in BIDDING_KEYWORDS
    )


# ==========================================
# SINGLE-PUMP IDENTIFICATION HELPERS
# ==========================================

def has_explicit_pump_heading(df):
    """
    Detects explicit pump headings in the first column.
    """

    numbered_patterns = [
        r"^pump\s*(?:no\.?|number)?\s*[-:]?\s*\d+$",
        r"^p[- ]\d+$"
    ]

    descriptive_pattern = (
        r"\b(?:raw|clear|treated|sewage|sludge|"
        r"fire|booster|feed|cooling|drainage)\s+"
        r"(?:water\s+)?pump\b"
    )

    for value in df.iloc[:, 0].tolist():

        if is_empty(value):
            continue

        label = normalize_label(value)

        if any(
            re.search(pattern, label)
            for pattern in numbered_patterns
        ):
            return True

        if re.search(descriptive_pattern, label):
            return True

    return False


def has_multiple_quantity(value):
    """
    Avoids assigning one pump identity when quantity is greater than one.
    """

    if is_empty(value):
        return False

    text = str(value).strip().lower()

    match = re.search(r"\d+(?:\.\d+)?", text)

    if not match:
        return False

    try:
        return float(match.group()) > 1
    except ValueError:
        return False


def can_assign_single_pump(df, technical_records):
    """
    Assign a default identity only when the sheet contains
    one unambiguous set of technical fields.
    """

    if not technical_records:
        return False

    if has_explicit_pump_heading(df):
        return False

    fields = [
        record["field"]
        for record in technical_records
    ]

    if len(fields) != len(set(fields)):
        return False

    for record in technical_records:

        if record["field"] in [
            "quantity",
            "working_quantity",
            "standby_quantity",
            "total_quantity"
        ]:

            if has_multiple_quantity(record["value"]):
                return False

    return True


# ==========================================
# RECORD CREATION
# ==========================================

def make_record(
    field,
    value,
    sheet_name,
    row_number,
    pump_name=None,
    column_name=None
):

    record = {
        "field": field,
        "value": str(value).strip(),
        "sheet_name": sheet_name,
        "row_number": row_number
    }

    if pump_name:
        record["pump_name"] = str(pump_name).strip()

    if column_name:
        record["column_name"] = str(column_name).strip()

    return record


# ==========================================
# 1. KEY-VALUE EXTRACTION
# ==========================================

def extract_key_value_layout(
    df,
    sheet_name,
    pump_requirements,
    bidding_conditions
):

    temporary_records = []

    for index, row in df.iterrows():

        if len(row) < 2:
            continue

        field_value = row.iloc[0]
        requirement_value = row.iloc[1]

        if (
            is_empty(field_value)
            or is_empty(requirement_value)
        ):
            continue

        field = normalize_label(field_value)
        value = str(requirement_value).strip()

        if not field or field in HEADER_LABELS:
            continue

        row_number = int(index) + 1

        canonical_field = get_canonical_field(field)

        if canonical_field:

            temporary_records.append(
                make_record(
                    canonical_field,
                    value,
                    sheet_name,
                    row_number
                )
            )

        else:

            bidding_conditions.append({
                "field": field,
                "condition": f"{field}: {value}",
                "value": value,
                "sheet_name": sheet_name,
                "row_number": row_number
            })

    # Single-pump fallback
    if can_assign_single_pump(df, temporary_records):

        for record in temporary_records:
            record["pump_name"] = "Pump 1 (name not stated)"

    pump_requirements.extend(temporary_records)


# ==========================================
# 2. ROW-WISE PUMP TABLE EXTRACTION
# ==========================================

def extract_row_wise_pump_table(
    df,
    sheet_name,
    pump_requirements
):

    for header_index in range(len(df)):

        header_row = df.iloc[header_index]

        headers = [
            normalize_label(value)
            for value in header_row.tolist()
        ]

        field_columns = {}
        pump_name_column = None

        for column_index, header in enumerate(headers):

            canonical_field = get_canonical_field(header)

            if canonical_field:
                field_columns[column_index] = canonical_field

            if is_pump_name_column(header):
                pump_name_column = column_index

        if len(field_columns) < 2:
            continue

        if pump_name_column is None:
            continue

        temporary_records = []

        for row_index in range(header_index + 1, len(df)):

            row = df.iloc[row_index]

            pump_name_value = row.iloc[pump_name_column]

            if is_empty(pump_name_value):
                continue

            pump_name = str(pump_name_value).strip()

            if normalize_label(pump_name) in HEADER_LABELS:
                break

            for column_index, canonical_field in field_columns.items():

                value = row.iloc[column_index]

                if is_empty(value):
                    continue

                temporary_records.append(
                    make_record(
                        canonical_field,
                        value,
                        sheet_name,
                        row_index + 1,
                        pump_name=pump_name,
                        column_name=headers[column_index]
                    )
                )

        if temporary_records:

            pump_requirements.extend(temporary_records)

            return True

    return False


# ==========================================
# 3. COLUMN-WISE PUMP TABLE EXTRACTION
# ==========================================

def extract_column_wise_pump_table(
    df,
    sheet_name,
    pump_requirements
):

    for header_index in range(len(df)):

        header_row = df.iloc[header_index]

        headers = [
            normalize_label(value)
            for value in header_row.tolist()
        ]

        if len(headers) < 3:
            continue

        first_header = headers[0]

        if first_header not in HEADER_LABELS:
            continue

        pump_columns = {
            column_index: header
            for column_index, header in enumerate(headers[1:], start=1)
            if header
        }

        if len(pump_columns) < 2:
            continue

        found_fields = 0
        temporary_records = []

        for row_index in range(header_index + 1, len(df)):

            row = df.iloc[row_index]

            parameter = normalize_label(row.iloc[0])

            canonical_field = get_canonical_field(parameter)

            if canonical_field is None:
                continue

            found_fields += 1

            for column_index, pump_name in pump_columns.items():

                value = row.iloc[column_index]

                if is_empty(value):
                    continue

                temporary_records.append(
                    make_record(
                        canonical_field,
                        value,
                        sheet_name,
                        row_index + 1,
                        pump_name=pump_name,
                        column_name=pump_name
                    )
                )

        if found_fields >= 2:

            pump_requirements.extend(temporary_records)

            return True

    return False



# ==========================================
# 4. LONG-FORMAT PUMP TABLE EXTRACTION
# ==========================================

def extract_long_format_pump_table(df, sheet_name, pump_requirements):
    """
    Extract normalized records from tables shaped like:
    Tender Ref | Pump Tag | Parameter | Value | Unit | Notes

    This format is common in exported tender schedules and is distinct
    from the existing wide row-wise and column-wise layouts.
    """
    for header_index in range(len(df)):
        headers = [normalize_label(value) for value in df.iloc[header_index].tolist()]

        pump_column = next(
            (i for i, value in enumerate(headers)
             if value in {"pump tag", "pump name", "pump", "equipment tag", "tag no", "tag number"}),
            None
        )
        parameter_column = next(
            (i for i, value in enumerate(headers)
             if value in {"parameter", "field", "attribute", "technical parameter", "specification"}),
            None
        )
        value_column = next(
            (i for i, value in enumerate(headers)
             if value in {"value", "requirement", "specified value", "parameter value"}),
            None
        )
        unit_column = next(
            (i for i, value in enumerate(headers) if value in {"unit", "uom", "units"}),
            None
        )

        if pump_column is None or parameter_column is None or value_column is None:
            continue

        if len({pump_column, parameter_column, value_column}) < 3:
            continue

        extracted = []
        for row_index in range(header_index + 1, len(df)):
            row = df.iloc[row_index]
            pump_value = row.iloc[pump_column]
            parameter_value = row.iloc[parameter_column]
            value = row.iloc[value_column]

            if is_empty(pump_value) or is_empty(parameter_value) or is_empty(value):
                continue
            if normalize_label(value) in {
                "not stated", "not specified", "not provided",
                "not applicable", "n/a", "na", "none", "unspecified"
            }:
                continue

            field = get_canonical_field(parameter_value)
            if not field:
                continue

            value_text = str(value).strip()
            if unit_column is not None and not is_empty(row.iloc[unit_column]):
                unit_text = str(row.iloc[unit_column]).strip()
                if unit_text and not re.search(rf"\b{re.escape(unit_text)}\s*$", value_text, re.I):
                    value_text = f"{value_text} {unit_text}"

            record = make_record(
                field,
                value_text,
                sheet_name,
                row_index + 1,
                pump_name=pump_value,
                column_name=headers[value_column]
            )
            extracted.append(record)

        if extracted:
            pump_requirements.extend(extracted)
            return True

    return False


# ==========================================
# 5. PROCUREMENT TABLE EXTRACTION
# ==========================================

def extract_procurement_line_items(df, sheet_name):
    """Extract generic procurement/BOQ rows without treating them as pump designs."""
    for header_index in range(len(df)):
        headers = [normalize_label(value) for value in df.iloc[header_index].tolist()]

        description_column = next(
            (i for i, value in enumerate(headers)
             if value in {"description", "item description", "item", "particulars", "material description"}),
            None
        )
        quantity_column = next(
            (i for i, value in enumerate(headers)
             if value in {"quantity", "qty", "quantity required", "required quantity"}),
            None
        )
        if description_column is None or quantity_column is None:
            continue

        code_column = next(
            (i for i, value in enumerate(headers)
             if value in {"line", "line no", "line number", "item code", "item no", "item number"}),
            None
        )
        pump_column = next(
            (i for i, value in enumerate(headers)
             if value in {"pump tag", "pump name", "pump", "equipment tag", "tag no"}),
            None
        )
        unit_column = next(
            (i for i, value in enumerate(headers) if value in {"unit", "uom", "units"}),
            None
        )
        location_column = next(
            (i for i, value in enumerate(headers)
             if value in {"delivery location", "delivery address", "plant", "location"}),
            None
        )

        items = []
        for row_index in range(header_index + 1, len(df)):
            row = df.iloc[row_index]
            description = row.iloc[description_column]
            quantity_value = row.iloc[quantity_column]
            if is_empty(description) or is_empty(quantity_value):
                continue

            match = re.search(r"\d+(?:\.\d+)?", str(quantity_value))
            if not match:
                continue
            quantity_number = float(match.group())
            quantity = int(quantity_number) if quantity_number.is_integer() else quantity_number

            def cell(column):
                if column is None or is_empty(row.iloc[column]):
                    return None
                return str(row.iloc[column]).strip()

            items.append({
                "item_code": cell(code_column),
                "item_description": str(description).strip(),
                "pump_id": cell(pump_column),
                "quantity_required": quantity,
                "unit": cell(unit_column),
                "delivery_location": cell(location_column),
                "source": None,
                "page_number": None,
                "sheet_name": sheet_name,
                "row_number": row_index + 1,
                "extraction_method": "Pandas/Excel procurement table"
            })

        if items:
            return items

    return []


# ==========================================
# 4. MAIN EXCEL EXTRACTION FUNCTION
# ==========================================

def extract_excel_requirements(file_path):

    excel_file = pd.ExcelFile(file_path)

    pump_requirements = []
    bidding_conditions = []
    procurement_line_items = []
    tender_references = []

    for sheet_name in excel_file.sheet_names:

        df = pd.read_excel(
            excel_file,
            sheet_name=sheet_name,
            header=None
        )

        if df.empty:
            continue

        # Retain tender references from tabular schedules for revision linking.
        for header_index in range(len(df)):
            headers = [normalize_label(value) for value in df.iloc[header_index].tolist()]
            reference_column = next(
                (i for i, header in enumerate(headers)
                 if header in {"tender ref", "tender reference", "tender id", "tender number"}),
                None
            )
            if reference_column is not None:
                for row_index in range(header_index + 1, len(df)):
                    reference_value = df.iloc[row_index, reference_column]
                    if not is_empty(reference_value):
                        reference = str(reference_value).strip()
                        if reference not in tender_references:
                            tender_references.append(reference)
                break

        # Procurement/BOQ rows are independent of pump design specifications.
        sheet_procurement = extract_procurement_line_items(df, sheet_name)
        if sheet_procurement:
            procurement_line_items.extend(sheet_procurement)
            continue

        # Try long-format tables before existing wide layouts.
        long_format_found = extract_long_format_pump_table(
            df, sheet_name, pump_requirements
        )

        # Existing row-wise table.
        row_wise_found = False
        if not long_format_found:
            row_wise_found = extract_row_wise_pump_table(
                df,
                sheet_name,
                pump_requirements
            )

        # Existing column-wise table.
        column_wise_found = False
        if not long_format_found and not row_wise_found:
            column_wise_found = extract_column_wise_pump_table(
                df,
                sheet_name,
                pump_requirements
            )

        # Existing key-value layout.
        if not long_format_found and not row_wise_found and not column_wise_found:
            extract_key_value_layout(
                df,
                sheet_name,
                pump_requirements,
                bidding_conditions
            )

    return {
        "pump_requirements": pump_requirements,
        "bidding_conditions": bidding_conditions,
        "procurement_line_items": procurement_line_items,
        "tender_references": tender_references
    }
