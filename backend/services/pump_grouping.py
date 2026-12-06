
from collections import defaultdict
import re


def normalize_pump_id(pump_id):
    """
    Normalize common pump references:
    Pump 101, Transfer Pump (P-101), P-101 -> P-101.

    Descriptive names without a confirmed pump number are
    preserved rather than guessed.
    """

    if not pump_id:
        return None

    original = str(pump_id).strip()

    # Look for explicit pump number in the identity.
    match = re.search(
        r"\b(?:pump\s*)?P?[-\s]*(\d{1,4})\b",
        original,
        re.IGNORECASE
    )

    if match:
        return f"P-{int(match.group(1)):03d}"

    return original


def group_pump_requirements(pump_requirements):

    grouped_pumps = defaultdict(dict)
    unassigned_requirements = []

    for requirement in pump_requirements:

        original_pump_id = requirement.get("pump_id")
        pump_id = normalize_pump_id(original_pump_id)

        field = requirement.get("field")
        value = requirement.get("value")

        if not pump_id or not field:
            unassigned_requirements.append(requirement)
            continue

        pump = grouped_pumps[pump_id]

        if field not in pump:
            pump[field] = []

        pump[field].append({
            "value": value,
            "source": requirement.get("source"),
            "page_number": requirement.get("page_number"),
            "sheet_name": requirement.get("sheet_name"),
            "row_number": requirement.get("row_number"),
            "column_name": requirement.get("column_name"),
            "extraction_method": requirement.get(
                "extraction_method"
            )
        })

    pumps = []

    for pump_id, specifications in grouped_pumps.items():

        pumps.append({
            "pump_id": pump_id,
            "specifications": specifications
        })

    return {
        "total_identified_pumps": len(pumps),
        "pumps": pumps,
        "unassigned_requirements": unassigned_requirements
    }
