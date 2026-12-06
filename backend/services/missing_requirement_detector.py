from collections import defaultdict


# Parameters required for each identified pump.
# Keep component-level materials and sealing arrangement separate from
# generic pump material / mechanical-seal fields.
TRACKED_FIELDS = {
    "pump_type": "Pump Type",
    "flow_rate": "Flow Rate",
    "head": "Head",
    "motor_power": "Motor Power",
    "material": "General Pump Material",
    "casing_material": "Casing Material",
    "impeller_material": "Impeller Material",
    "shaft_material": "Shaft Material",
    "sealing_type": "Sealing Arrangement",
    "motor_type": "Motor Type",
    "speed": "Speed",
    "efficiency": "Efficiency",
    "voltage": "Voltage",
    "quantity": "Technical Quantity",
    "working_quantity": "Working Quantity",
    "standby_quantity": "Standby Quantity",
    "mechanical_seal": "Mechanical Seal Details",
    "pressure_rating": "Pressure Rating",
    "motor_enclosure": "Motor Enclosure",
    "protection_class": "Protection Class",
    "insulation_class": "Insulation Class",
    "noise_level": "Noise Level",
    "fasteners_material": "Fasteners Material",
}


# These fields are explicitly shared by all pumps in the current
# TenderIQ extraction design when they appear without a pump identity.
# Do not automatically apply every unassigned requirement to every pump.
COMMON_APPLICABLE_FIELDS = {
    "motor_enclosure",
    "protection_class",
    "insulation_class",
    "noise_level",
}


DOCUMENT_TRACKED_FIELDS = {
    **TRACKED_FIELDS,
    "total_quantity": "Total Quantity",
}


def _source_location(record):
    """Return the source metadata retained for an extracted requirement."""
    return {
        "source": record.get("source"),
        "page_number": record.get("page_number"),
        "sheet_name": record.get("sheet_name"),
        "row_number": record.get("row_number"),
        "column_name": record.get("column_name"),
        "extraction_method": record.get("extraction_method"),
    }


def _normalise_text(value):
    return " ".join(str(value or "").strip().lower().split())


def _is_gland_packing(specifications):
    """True when a non-mechanical sealing arrangement is explicitly stated."""
    values = specifications.get("sealing_type", [])
    return any("gland packing" in _normalise_text(item.get("value")) for item in values)


def _component_materials_cover_general_material(specifications):
    """
    A generic 'material' field is not independently missing when the tender
    explicitly specifies casing, impeller and shaft materials separately.
    This does not combine or overwrite those component-level values.
    """
    required_components = ("casing_material", "impeller_material", "shaft_material")
    return all(specifications.get(field) for field in required_components)


def build_field_report(
    specifications,
    tracked_fields=TRACKED_FIELDS,
    common_specifications=None,
):
    """
    Build a found/missing/not-applicable report.

    Common specifications are merged only for fields explicitly approved
    in COMMON_APPLICABLE_FIELDS. Original extracted records are not mutated.
    """
    common_specifications = common_specifications or {}

    found_fields = []
    missing_fields = []
    not_applicable_fields = []

    for field, label in tracked_fields.items():
        pump_records = specifications.get(field, [])
        common_records = common_specifications.get(field, [])
        records = list(pump_records) + list(common_records)

        if records:
            if pump_records and common_records:
                applicability = "Pump-specific and common requirement"
            elif common_records:
                applicability = "Common requirement"
            else:
                applicability = "Pump-specific requirement"

            found_fields.append({
                "field": field,
                "label": label,
                "values": [record.get("value") for record in records],
                "sources": list(dict.fromkeys(
                    record.get("source", "Unknown") for record in records
                )),
                "source_locations": [_source_location(record) for record in records],
                "status": "Found",
                "applicability": applicability,
            })
            continue

        # If the explicit sealing arrangement itself names a mechanical seal,
        # use that same source-backed value to satisfy the mechanical-seal
        # details check. This avoids a false missing result when the extractor
        # stores the phrase under sealing_type (for example,
        # "mechanical seal, cartridge type").
        if field == "mechanical_seal":
            sealing_records = specifications.get("sealing_type", [])
            mechanical_records = [
                record for record in sealing_records
                if "mechanical seal" in _normalise_text(record.get("value"))
            ]
            if mechanical_records:
                found_fields.append({
                    "field": field,
                    "label": label,
                    "values": [record.get("value") for record in mechanical_records],
                    "sources": list(dict.fromkeys(
                        record.get("source", "Unknown") for record in mechanical_records
                    )),
                    "source_locations": [
                        _source_location(record) for record in mechanical_records
                    ],
                    "status": "Found",
                    "applicability": "Explicitly stated in sealing arrangement",
                })
                continue

        # A stated gland-packing arrangement is an alternative to a
        # mechanical seal. Do not report a mechanical seal as missing.
        if field == "mechanical_seal" and _is_gland_packing(specifications):
            sealing_records = specifications.get("sealing_type", [])
            not_applicable_fields.append({
                "field": field,
                "label": label,
                "status": "Not applicable based on stated sealing arrangement",
                "reason": "Gland packing is specified as the sealing arrangement.",
                "related_values": [
                    record.get("value") for record in sealing_records
                ],
                "source_locations": [
                    _source_location(record) for record in sealing_records
                ],
            })
            continue

        # If all major component materials are explicitly specified, avoid
        # a duplicate generic-material gap. Keep each component value separate.
        if field == "material" and _component_materials_cover_general_material(specifications):
            component_fields = (
                "casing_material", "impeller_material", "shaft_material"
            )
            component_records = [
                record
                for component_field in component_fields
                for record in specifications.get(component_field, [])
            ]
            not_applicable_fields.append({
                "field": field,
                "label": label,
                "status": "Covered by component-level material specifications",
                "reason": (
                    "Casing, impeller and shaft materials are specified "
                    "separately; no single generic pump-material value is assumed."
                ),
                "related_values": [
                    {
                        "component": component_field,
                        "values": [
                            record.get("value")
                            for record in specifications.get(component_field, [])
                        ],
                    }
                    for component_field in component_fields
                ],
                "source_locations": [
                    _source_location(record) for record in component_records
                ],
            })
            continue

        missing_fields.append({
            "field": field,
            "label": label,
            "status": "Not found in extracted content",
        })

    return {
        "found_count": len(found_fields),
        "missing_count": len(missing_fields),
        "not_applicable_count": len(not_applicable_fields),
        "found_fields": found_fields,
        "missing_fields": missing_fields,
        "not_applicable_fields": not_applicable_fields,
    }


def _collect_unassigned_requirements(requirements):
    """
    Organize unassigned requirements by source and field.

    Only explicitly common fields are propagated to each pump. All other
    unassigned requirements remain in document-level reports for review.
    """
    unassigned_by_source = defaultdict(lambda: defaultdict(list))
    common_specifications = defaultdict(list)

    for requirement in requirements:
        source = requirement.get("source", "Unknown")
        field = requirement.get("field")
        value = requirement.get("value")

        if not field or value is None:
            continue

        record = {
            "value": value,
            "source": source,
            "page_number": requirement.get("page_number"),
            "sheet_name": requirement.get("sheet_name"),
            "row_number": requirement.get("row_number"),
            "column_name": requirement.get("column_name"),
            "extraction_method": requirement.get("extraction_method"),
        }

        unassigned_by_source[source][field].append(record)

        if field in COMMON_APPLICABLE_FIELDS:
            common_specifications[field].append(record)

    return unassigned_by_source, common_specifications


def detect_missing_requirements(grouped_result):
    pump_reports = []

    unassigned_requirements = grouped_result.get(
        "unassigned_requirements", []
    )
    unassigned_by_source, common_specifications = (
        _collect_unassigned_requirements(unassigned_requirements)
    )

    for pump in grouped_result.get("pumps", []):
        field_report = build_field_report(
            pump.get("specifications", {}),
            TRACKED_FIELDS,
            common_specifications,
        )

        pump_reports.append({
            "pump_id": pump.get("pump_id", "Unknown pump"),
            **field_report,
        })

    unassigned_reports = []

    for source, specifications in unassigned_by_source.items():
        field_report = build_field_report(
            specifications,
            DOCUMENT_TRACKED_FIELDS,
        )

        unassigned_reports.append({
            "source_document": source,
            "scope": "Document-level; pump identity not established",
            **field_report,
        })

    return {
        "total_pumps_analyzed": len(pump_reports),
        "pump_reports": pump_reports,
        "total_unassigned_documents_analyzed": len(unassigned_reports),
        "unassigned_document_reports": unassigned_reports,
        "tracked_parameters": len(TRACKED_FIELDS),
        "document_tracked_parameters": len(DOCUMENT_TRACKED_FIELDS),
    }
