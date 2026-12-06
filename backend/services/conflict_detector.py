
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re


# ==========================================
# UNIT CONVERSION CONFIGURATION
# ==========================================

UNIT_CONVERSIONS = {
    "flow_rate": {
        "canonical_unit": "m3/hr",
        "units": {
            "m3/hr": Decimal("1"),
            "m3/h": Decimal("1"),
            "m3/hour": Decimal("1"),
            "m3perhr": Decimal("1"),
            "m3/min": Decimal("60"),
            "m3/s": Decimal("3600"),
            "l/min": Decimal("0.06"),
            "lpm": Decimal("0.06"),
            "litre/min": Decimal("0.06"),
            "liter/min": Decimal("0.06"),
            "l/s": Decimal("3.6"),
            "litre/s": Decimal("3.6"),
            "liter/s": Decimal("3.6"),
            "gpm": Decimal("0.2271247")
        }
    },

    "head": {
        "canonical_unit": "m",
        "units": {
            "m": Decimal("1"),
            "meter": Decimal("1"),
            "meters": Decimal("1"),
            "metre": Decimal("1"),
            "metres": Decimal("1"),
            "ft": Decimal("0.3048"),
            "feet": Decimal("0.3048"),
            "foot": Decimal("0.3048")
        }
    },

    "pressure": {
        "canonical_unit": "kPa",
        "units": {
            "pa": Decimal("0.001"),
            "kpa": Decimal("1"),
            "mpa": Decimal("1000"),
            "bar": Decimal("100"),
            "psi": Decimal("6.894757293")
        }
    },

    "motor_power": {
        "canonical_unit": "kW",
        "units": {
            "w": Decimal("0.001"),
            "kw": Decimal("1"),
            "hp": Decimal("0.745699872"),
            "horsepower": Decimal("0.745699872")
        }
    }
}


# ==========================================
# BASIC NORMALIZATION
# ==========================================

def normalize_field(field):
    return re.sub(
        r"[\s_-]+",
        "_",
        str(field).strip().lower()
    )


def normalize_unit(unit):
    unit = str(unit).strip().lower()

    unit = unit.replace("³", "3")
    unit = unit.replace("^", "")
    unit = unit.replace(" ", "")
    unit = unit.replace("·", "")

    return unit


# ==========================================
# MATERIAL NORMALIZATION
# ==========================================

def normalize_material(value):
    """
    Normalize common equivalent material descriptions.

    Examples:
    Stainless Steel SS316 -> stainless steel ss316
    SS316 -> stainless steel ss316

    Cast Iron with SS304 impeller
    Cast Iron / SS304 impeller
    -> cast iron with ss304 impeller

    Other descriptions retain conservative text normalization.
    """

    text = str(value).strip().lower()

    text = re.sub(r"\s+", " ", text)
    text = text.replace("&", " and ")

    # Stainless Steel SS316 and SS316
    if re.search(r"\bss\s*316\b", text):
        if "stainless" in text or re.fullmatch(
            r"\s*ss\s*316\s*",
            text
        ):
            return "stainless steel ss316"

    # Cast Iron with SS304 impeller and
    # Cast Iron / SS304 impeller
    if (
        "cast iron" in text
        and re.search(r"\bss\s*304\b", text)
        and "impeller" in text
    ):
        return "cast iron with ss304 impeller"

    # Conservative fallback
    text = re.sub(r"[/,]+", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ==========================================
# UNIT-AWARE VALUE NORMALIZATION
# ==========================================

def normalize_value(value, field=None):
    """
    Normalize a value for comparison.

    Supported technical units are converted into
    standard comparison units.

    Original extracted values remain unchanged.
    """

    text = str(value).strip()

    if not text:
        return ""

    if field:

        normalized_field = normalize_field(field)

        conversion = UNIT_CONVERSIONS.get(
            normalized_field
        )

        if conversion:

            pattern = (
                r"^\s*"
                r"([-+]?\d[\d,]*(?:\.\d+)?|[-+]?\.\d+)"
                r"\s*"
                r"(.+?)"
                r"\s*$"
            )

            match = re.match(pattern, text)

            if match:

                number_text = match.group(1).replace(
                    ",", ""
                )

                unit_text = normalize_unit(
                    match.group(2)
                )

                factor = conversion["units"].get(
                    unit_text
                )

                if factor is not None:

                    try:

                        number = Decimal(number_text)

                        converted = number * factor

                        converted = converted.quantize(
                            Decimal("0.001"),
                            rounding=ROUND_HALF_UP
                        )

                        return (
                            f"{converted:.3f} "
                            f"{conversion['canonical_unit']}"
                        )

                    except InvalidOperation:
                        pass

    return re.sub(
        r"\s+",
        " ",
        text
    ).strip().lower()


# ==========================================
# FIELD-AWARE COMPARISON NORMALIZATION
# ==========================================

def normalize_comparison_value(value, field=None):

    normalized_field = normalize_field(field) if field else None

    if normalized_field == "material":
        return normalize_material(value)

    return normalize_value(value, field)


# ==========================================
# BUILD VALUE GROUPS
# ==========================================

def build_value_groups(records, field=None):
    """
    Group records containing equivalent normalized values.

    Preserve original values, source filenames and locations.
    """

    value_groups = {}

    for record in records:

        value = record.get("value")

        if value is None:
            continue

        normalized = normalize_comparison_value(
            value,
            field
        )

        if not normalized:
            continue

        if normalized not in value_groups:

            value_groups[normalized] = {
                "value": value,
                "normalized_value": normalized,
                "original_values": [],
                "sources": [],
                "source_locations": []
            }

        group = value_groups[normalized]

        original_entry = {
            "value": value,
            "source": record.get("source", "Unknown"),
            "record_role": record.get("record_role", "tender_requirement")
        }

        if original_entry not in group["original_values"]:
            group["original_values"].append(
                original_entry
            )

        source = record.get("source", "Unknown")

        if source not in group["sources"]:
            group["sources"].append(source)

        location = {
            "source": source,
            "page_number": record.get("page_number"),
            "sheet_name": record.get("sheet_name"),
            "row_number": record.get("row_number"),
            "extraction_method": record.get(
                "extraction_method"
            ),
            "record_role": record.get("record_role", "tender_requirement")
        }

        if location not in group["source_locations"]:
            group["source_locations"].append(
                location
            )

    return list(value_groups.values())


# ==========================================
# MAIN CONFLICT DETECTOR
# ==========================================

def detect_conflicts(pump_requirements, vendor_deviations=None):

    vendor_deviations = vendor_deviations or []
    pump_groups = defaultdict(list)
    unassigned_groups = defaultdict(list)

    for requirement in pump_requirements:

        field = requirement.get("field")
        pump_id = requirement.get("pump_id")

        if not field:
            continue

        if requirement.get("value") is None:
            continue

        if pump_id:

            pump_groups[
                (pump_id, field)
            ].append(requirement)

        else:

            unassigned_groups[field].append(
                requirement
            )

    confirmed_conflicts = []
    consistent_requirements = []
    unresolved_discrepancies = []

    # ==================================
    # 1. IDENTIFIED PUMP COMPARISON
    # ==================================

    for (pump_id, field), records in pump_groups.items():

        value_groups = build_value_groups(
            records,
            field
        )

        if len(value_groups) > 1:

            confirmed_conflicts.append({

                "pump_id": pump_id,
                "field": field,
                "status": "Conflict",
                "scope": "Identified pump",
                "different_values": value_groups,

                "message": (
                    "Different values were found for the same "
                    "identified pump. Verify the source documents."
                )
            })

        elif len(value_groups) == 1:

            consistent_requirements.append({

                "pump_id": pump_id,
                "field": field,
                "value": value_groups[0]["value"],
                "sources": value_groups[0]["sources"],
                "source_locations": value_groups[0][
                    "source_locations"
                ],
                "normalized_value": value_groups[0][
                    "normalized_value"
                ],
                "original_values": value_groups[0][
                    "original_values"
                ],
                "status": "Consistent"
            })

    # ==================================
    # 2. UNASSIGNED REQUIREMENT COMPARISON
    # ==================================

    for field, records in unassigned_groups.items():

        value_groups = build_value_groups(
            records,
            field
        )

        if len(value_groups) > 1:

            unresolved_discrepancies.append({

                "field": field,
                "status": "Potential discrepancy",
                "scope": "Pump identity not established",
                "different_values": value_groups,

                "message": (
                    "Different values were found in the source "
                    "documents, but the corresponding pump could "
                    "not be identified. Verify whether these "
                    "documents describe the same pump."
                )
            })

        elif len(value_groups) == 1:

            consistent_requirements.append({

                "pump_id": None,
                "field": field,
                "value": value_groups[0]["value"],
                "sources": value_groups[0]["sources"],
                "source_locations": value_groups[0][
                    "source_locations"
                ],
                "normalized_value": value_groups[0][
                    "normalized_value"
                ],
                "original_values": value_groups[0][
                    "original_values"
                ],
                "status": "Document-level consistent"
            })

    # ==================================
    # 3. VENDOR DEVIATION REVIEW
    # ==================================

    for vendor_record in vendor_deviations:
        field = vendor_record.get("field")
        pump_id = vendor_record.get("pump_id")
        if not field or vendor_record.get("value") is None:
            continue

        baseline_records = list(pump_groups.get((pump_id, field), []))
        baseline_scope = "Identified pump"
        if not baseline_records:
            baseline_records = list(unassigned_groups.get(field, []))
            baseline_scope = "Shared/document-level requirement"

        if not baseline_records:
            unresolved_discrepancies.append({
                "pump_id": pump_id,
                "field": field,
                "status": "Vendor proposal - baseline not found",
                "scope": "Vendor deviation",
                "different_values": build_value_groups([vendor_record], field),
                "message": (
                    "A vendor-proposed value was extracted, but no matching "
                    "purchaser requirement was found. Manual comparison is required."
                )
            })
            continue

        combined_records = baseline_records + [vendor_record]
        value_groups = build_value_groups(combined_records, field)

        if len(value_groups) > 1:
            unresolved_discrepancies.append({
                "pump_id": pump_id,
                "field": field,
                "status": "Potential vendor deviation",
                "scope": baseline_scope,
                "different_values": value_groups,
                "message": (
                    "The vendor-proposed value differs from the purchaser "
                    "requirement. This is a review item, not an approved tender change."
                )
            })

    # ==================================
    # 4. FINAL CONFLICT REPORT
    # ==================================

    return {

        "total_conflicts": len(confirmed_conflicts),

        "conflicts": confirmed_conflicts,

        "total_unresolved_discrepancies": len(
            unresolved_discrepancies
        ),

        "vendor_deviation_reviews": sum(
            1 for item in unresolved_discrepancies
            if item.get("scope") == "Vendor deviation"
        ),

        "unresolved_discrepancies": unresolved_discrepancies,

        "total_consistent_requirements": len(
            consistent_requirements
        ),

        "consistent_requirements": consistent_requirements
    }
