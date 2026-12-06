
import json
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


def json_report_bytes(report):
    """Convert the complete analysis report into downloadable JSON bytes."""
    content = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        default=str
    )
    return content.encode("utf-8")


def safe_json(value):
    """Convert nested values into readable JSON for Excel cells."""
    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)

    return str(value)


def source_location_text(locations):
    """Format source locations without losing page or Excel references."""
    if not locations:
        return ""

    if isinstance(locations, dict):
        locations = [locations]

    formatted = []

    for location in locations:
        if not isinstance(location, dict):
            formatted.append(str(location))
            continue

        parts = []

        if location.get("source"):
            parts.append(str(location["source"]))

        if location.get("page_number") is not None:
            parts.append(f"Page {location['page_number']}")

        if location.get("sheet_name"):
            parts.append(f"Sheet: {location['sheet_name']}")

        if location.get("row_number") is not None:
            parts.append(f"Row: {location['row_number']}")

        if location.get("column_name"):
            parts.append(f"Column: {location['column_name']}")

        formatted.append(
            " | ".join(parts) if parts else safe_json(location)
        )

    return "; ".join(formatted)


def flatten_nested_records(data, parent_key=""):
    """Flatten nested dictionaries and lists into rows."""
    rows = []

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                rows.append({
                    "section": parent_key,
                    **{
                        key: safe_json(value)
                        for key, value in item.items()
                    }
                })
            else:
                rows.append({
                    "section": parent_key,
                    "value": safe_json(item)
                })

    elif isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                rows.extend(flatten_nested_records(value, key))

            elif isinstance(value, dict):
                rows.append({
                    "section": parent_key or key,
                    "field": key,
                    "details": safe_json(value)
                })

            else:
                rows.append({
                    "section": parent_key,
                    "field": key,
                    "value": safe_json(value)
                })

    return rows


def build_summary_rows(report):
    """Build the executive summary worksheet."""
    technical = report.get("technical_analysis", {})
    bidding = report.get("bidding_analysis", {})
    revision = report.get("revision_analysis", {})

    review = revision.get("effective_requirement_review", {})
    conflicts = technical.get("conflict_analysis", {})

    return [
        ["Metric", "Value"],
        ["Total Documents", report.get("total_documents", 0)],
        ["Procurement Line Items", report.get("procurement_analysis", {}).get("total_line_items", 0)],
        ["Procurement Total Quantity", report.get("procurement_analysis", {}).get("total_quantity", 0)],
        [
            "Total Technical Requirements",
            technical.get("total_requirements", 0)
        ],
        [
            "Identified Pump Groups",
            technical.get("total_identified_pumps", 0)
        ],
        [
            "Confirmed Conflicts",
            conflicts.get("total_conflicts", 0)
        ],
        [
            "Potential Discrepancies",
            conflicts.get("total_unresolved_discrepancies", 0)
        ],
        [
            "Bidding Conditions",
            bidding.get("total_conditions", 0)
        ],
        [
            "Unique Bidding Conditions",
            bidding.get("unique_condition_count", 0)
        ],
        [
            "Duplicate Condition Groups",
            bidding.get(
                "duplicate_analysis", {}
            ).get("total_duplicate_groups", 0)
        ],
        [
            "Revision Candidates",
            review.get("summary", {}).get("revision_candidates", 0)
        ],
        [
            "Unchanged Revision Requirements",
            review.get("summary", {}).get("unchanged_requirements", 0)
        ],
        [
            "Explicit Removal Candidates",
            review.get("summary", {}).get(
                "explicitly_removed_requirements", 0
            )
        ],
        [
            "Unresolved Revision Requirements",
            review.get("summary", {}).get("unresolved_requirements", 0)
        ],
        [
            "Skipped Revision Comparisons",
            review.get("summary", {}).get("skipped_comparisons", 0)
        ],
        [
            "Automatic Revision Finalization",
            review.get("automatic_finalization", False)
        ]
    ]


def build_pump_rows(report):
    """Build pump specification rows."""
    technical = report.get("technical_analysis", {})
    rows = []

    for pump in technical.get("pumps", []):
        pump_id = pump.get("pump_id", "Unidentified pump")
        specifications = pump.get("specifications", {})

        for field, entries in specifications.items():

            if not isinstance(entries, list):
                entries = [entries]

            for entry in entries:

                if isinstance(entry, dict):
                    rows.append({
                        "pump_id": pump_id,
                        "field": field,
                        "value": safe_json(entry.get("value")),
                        "source": entry.get("source", ""),
                        "page_number": entry.get("page_number", ""),
                        "sheet_name": entry.get("sheet_name", ""),
                        "row_number": entry.get("row_number", ""),
                        "column_name": entry.get("column_name", ""),
                        "extraction_method": entry.get(
                            "extraction_method", ""
                        )
                    })

                else:
                    rows.append({
                        "pump_id": pump_id,
                        "field": field,
                        "value": safe_json(entry)
                    })

    for item in technical.get("unassigned_requirements", []):
        rows.append({
            "pump_id": "Unassigned",
            "field": item.get("field", ""),
            "value": safe_json(item.get("value")),
            "source": item.get("source", ""),
            "page_number": item.get("page_number", ""),
            "sheet_name": item.get("sheet_name", ""),
            "row_number": item.get("row_number", ""),
            "column_name": item.get("column_name", ""),
            "extraction_method": item.get("extraction_method", "")
        })

    return rows


def build_missing_rows(report):
    """
    Build missing requirement rows.

    Supports the actual detector structure:
    pump_reports -> found_fields / missing_fields

    Found field keys:
    label, values, status, sources, source_locations
    """

    technical = report.get("technical_analysis", {})
    missing = technical.get("missing_requirement_analysis", {}) or {}

    rows = []

    pump_reports = missing.get("pump_reports", [])

    if isinstance(pump_reports, dict):
        pump_reports = [pump_reports]

    for pump in pump_reports:

        if not isinstance(pump, dict):
            continue

        pump_id = (
            pump.get("pump_id")
            or pump.get("pump_name")
            or "Unidentified pump"
        )

        # Process successfully found parameters
        for field in pump.get("found_fields", []):

            if not isinstance(field, dict):
                continue

            label = (
                field.get("label")
                or field.get("field")
                or field.get("parameter")
                or "Unknown parameter"
            )

            values = field.get("values", [])

            if not values:
                values = field.get(
                    "value",
                    field.get("extracted_value", "")
                )

            if isinstance(values, list):
                extracted_value = ", ".join(
                    safe_json(value) for value in values
                )
            else:
                extracted_value = safe_json(values)

            locations = field.get(
                "source_locations",
                field.get("sources", field.get("source_location", []))
            )

            rows.append({
                "Pump ID": pump_id,
                "Parameter": label,
                "Status": field.get("status", "Found"),
                "Extracted Value": extracted_value,
                "Source Location": source_location_text(locations)
            })

        # Process missing parameters
        for field in pump.get("missing_fields", []):

            if isinstance(field, dict):
                label = (
                    field.get("label")
                    or field.get("field")
                    or field.get("parameter")
                    or "Unknown parameter"
                )

                status = field.get("status", "Missing")

            else:
                label = str(field)
                status = "Missing"

            rows.append({
                "Pump ID": pump_id,
                "Parameter": label,
                "Status": status,
                "Extracted Value": (
                    "Not stated in provided documents"
                ),
                "Source Location": ""
            })

        # Explicitly report parameters that are not applicable or covered
        # rather than silently omitting them from the exported workbook.
        for field in pump.get("not_applicable_fields", []):
            if not isinstance(field, dict):
                continue
            rows.append({
                "Pump ID": pump_id,
                "Parameter": field.get("label") or field.get("field") or "Unknown parameter",
                "Status": field.get("status", "Not applicable"),
                "Extracted Value": safe_json(
                    field.get("related_values", field.get("reason", ""))
                ),
                "Source Location": source_location_text(
                    field.get("source_locations", [])
                )
            })

    # Handle unassigned document reports if provided
    unassigned_reports = missing.get(
        "unassigned_document_reports",
        missing.get("unassigned_reports", [])
    )

    if isinstance(unassigned_reports, list):

        for document_report in unassigned_reports:

            if not isinstance(document_report, dict):
                continue

            source = (
                document_report.get("source")
                or document_report.get("document")
                or "Unassigned document"
            )

            for field in document_report.get("found_fields", []):

                if not isinstance(field, dict):
                    continue

                label = (
                    field.get("label")
                    or field.get("field")
                    or field.get("parameter")
                    or "Unknown parameter"
                )

                values = field.get(
                    "values",
                    field.get("value", "")
                )

                if isinstance(values, list):
                    extracted_value = ", ".join(
                        safe_json(value) for value in values
                    )
                else:
                    extracted_value = safe_json(values)

                locations = field.get(
                    "source_locations",
                    field.get("sources", [{"source": source}])
                )

                rows.append({
                    "Pump ID": "Unassigned",
                    "Parameter": label,
                    "Status": field.get("status", "Found"),
                    "Extracted Value": extracted_value,
                    "Source Location": source_location_text(locations)
                })

            for field in document_report.get("missing_fields", []):

                if isinstance(field, dict):
                    label = (
                        field.get("label")
                        or field.get("field")
                        or field.get("parameter")
                        or "Unknown parameter"
                    )
                else:
                    label = str(field)

                rows.append({
                    "Pump ID": "Unassigned",
                    "Parameter": label,
                    "Status": "Missing",
                    "Extracted Value": (
                        "Not stated in provided documents"
                    ),
                    "Source Location": source
                })

    if not rows:
        rows.append({
            "Pump ID": "",
            "Parameter": "",
            "Status": "No data",
            "Extracted Value": (
                "No missing-requirement records were returned."
            ),
            "Source Location": ""
        })

    return rows


def build_conflict_rows(report):
    """Build conflict and discrepancy worksheet."""
    technical = report.get("technical_analysis", {})
    conflict_analysis = technical.get("conflict_analysis", {})

    rows = []

    for section in [
        "conflicts",
        "unresolved_discrepancies",
        "consistent_requirements"
    ]:

        for item in conflict_analysis.get(section, []):

            if isinstance(item, dict):
                rows.append({
                    "record_type": section,
                    **{
                        key: safe_json(value)
                        for key, value in item.items()
                    }
                })

            else:
                rows.append({
                    "record_type": section,
                    "details": safe_json(item)
                })

    if not rows:
        rows.append({
            "record_type": "Summary",
            "details": (
                "No conflict or discrepancy records were returned."
            )
        })

    return rows


def build_bidding_rows(report):
    """Build bidding conditions worksheet."""
    bidding = report.get("bidding_analysis", {})
    rows = []

    for item in bidding.get("conditions", []):

        if not isinstance(item, dict):
            rows.append({
                "condition": safe_json(item)
            })
            continue

        row = {}

        for key, value in item.items():

            if key in ("source_locations", "sources"):

                if isinstance(value, list):
                    row[key] = source_location_text(value)
                else:
                    row[key] = safe_json(value)

            else:
                row[key] = safe_json(value)

        rows.append(row)

    return rows or [{
        "message": "No bidding conditions were returned."
    }]


def build_procurement_rows(report):
    """Build procurement line-item rows without merging them into pump designs."""
    procurement = report.get("procurement_analysis", {}) or {}
    rows = []
    for item in procurement.get("line_items", []) or []:
        if not isinstance(item, dict):
            rows.append({"description": safe_json(item)})
            continue
        rows.append({
            "item_code": item.get("item_code", ""),
            "item_description": item.get("item_description", ""),
            "pump_id": item.get("pump_id", ""),
            "capacity_m3_per_hr": item.get("capacity_m3_per_hr", ""),
            "quantity_required": item.get("quantity_required", ""),
            "unit": item.get("unit", ""),
            "delivery_location": item.get("delivery_location", ""),
            "source": item.get("source", ""),
            "page_number": item.get("page_number", ""),
            "sheet_name": item.get("sheet_name", ""),
            "row_number": item.get("row_number", ""),
            "extraction_method": item.get("extraction_method", ""),
        })
    return rows or [{"message": "No procurement line items were extracted."}]


def build_revision_rows(report):
    """Build revision impact worksheet."""
    revision = report.get("revision_analysis", {})
    impact = revision.get("impact_summary", {})

    rows = []

    for comparison in impact.get("comparisons", []):

        original_document = comparison.get(
            "original_document", ""
        )

        revision_document = comparison.get(
            "revision_document", ""
        )

        for change in comparison.get("changes", []):

            rows.append({
                "original_document": original_document,
                "revision_document": revision_document,
                "comparison_status": comparison.get(
                    "comparison_status", ""
                ),
                "field": change.get("field", ""),
                "original_value": safe_json(
                    change.get("original_value")
                ),
                "revised_value": safe_json(
                    change.get("revised_value")
                ),
                "change_status": change.get("status", ""),
                "interpretation": change.get(
                    "interpretation", ""
                ),
                "original_sources": source_location_text(
                    change.get("original_source_locations", [])
                ),
                "revised_sources": source_location_text(
                    change.get("revised_source_locations", [])
                )
            })

        if comparison.get("comparison_status") == "Skipped":

            rows.append({
                "original_document": original_document,
                "revision_document": revision_document,
                "comparison_status": "Skipped",
                "interpretation": comparison.get("reason", "")
            })

    return rows or [{
        "message": "No revision comparisons were returned."
    }]


def build_review_rows(report):
    """Build effective requirement review worksheet."""
    revision = report.get("revision_analysis", {})

    review = revision.get(
        "effective_requirement_review", {}
    )

    rows = []

    for item in review.get("review_items", []):

        rows.append({
            "original_document": item.get(
                "original_document", ""
            ),
            "revision_document": item.get(
                "revision_document", ""
            ),
            "field": item.get("field", ""),
            "original_value": safe_json(
                item.get("original_value")
            ),
            "revised_value": safe_json(
                item.get("revised_value")
            ),
            "candidate_value": safe_json(
                item.get("candidate_value")
            ),
            "review_status": item.get(
                "review_status", ""
            ),
            "verification_required": item.get(
                "verification_required", ""
            ),
            "reason": item.get("reason", ""),
            "original_sources": source_location_text(
                item.get("original_source_locations", [])
            ),
            "revised_sources": source_location_text(
                item.get("revised_source_locations", [])
            )
        })

    return rows or [{
        "message": (
            "No effective requirement review items were returned."
        )
    }]


def add_sheet(workbook, sheet_name, rows):
    """Create a formatted worksheet from a list of dictionaries."""
    worksheet = workbook.create_sheet(title=sheet_name)

    if not rows:
        worksheet.append(["No data available"])
        return

    headers = []

    for row in rows:

        for key in row.keys():

            if key not in headers:
                headers.append(key)

    worksheet.append(headers)

    for row in rows:

        worksheet.append([
            safe_json(row.get(header, ""))
            for header in headers
        ])

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    for cell in worksheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = header_fill

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    for row in worksheet.iter_rows(min_row=2):

        for cell in row:

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for column_cells in worksheet.columns:

        column_letter = get_column_letter(
            column_cells[0].column
        )

        max_length = 0

        for cell in column_cells:

            cell_length = len(
                str(cell.value or "")
            )

            max_length = max(
                max_length,
                min(cell_length, 45)
            )

        worksheet.column_dimensions[
            column_letter
        ].width = max(
            14,
            min(max_length + 2, 45)
        )

    worksheet.row_dimensions[1].height = 30


def excel_report_bytes(report):
    """Create a multi-sheet Excel workbook from a TenderIQ report."""
    workbook = Workbook()

    summary_sheet = workbook.active
    summary_sheet.title = "Executive Summary"

    for row in build_summary_rows(report):
        summary_sheet.append(row)

    for cell in summary_sheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    summary_sheet.column_dimensions["A"].width = 38
    summary_sheet.column_dimensions["B"].width = 28
    summary_sheet.freeze_panes = "A2"

    add_sheet(
        workbook,
        "Pump Specifications",
        build_pump_rows(report)
    )

    add_sheet(
        workbook,
        "Missing Requirements",
        build_missing_rows(report)
    )

    add_sheet(
        workbook,
        "Conflicts",
        build_conflict_rows(report)
    )

    add_sheet(
        workbook,
        "Bidding Conditions",
        build_bidding_rows(report)
    )

    add_sheet(
        workbook,
        "Procurement Line Items",
        build_procurement_rows(report)
    )

    add_sheet(
        workbook,
        "Revision Impact",
        build_revision_rows(report)
    )

    add_sheet(
        workbook,
        "Requirement Review",
        build_review_rows(report)
    )

    output = BytesIO()

    workbook.save(output)

    output.seek(0)

    return output
