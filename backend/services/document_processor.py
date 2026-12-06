
from io import BytesIO
import json
import pymupdf as fitz

from services.excel_extractor import extract_excel_requirements

from services.ocr_service import (
    extract_text_from_image
)


def process_document(filename, content):

    extension = filename.lower().rsplit(".", 1)[-1]

    # -------------------------
    # PDF PROCESSING
    # -------------------------

    if extension == "pdf":

        document = fitz.open(
            stream=content,
            filetype="pdf"
        )

        page_results = []
        combined_text_parts = []
        extraction_methods = set()
        document_tables = []

        try:

            total_pages = len(document)

            for page_index, page in enumerate(document):

                # First try digital text extraction
                page_text = page.get_text("text").strip()

                extraction_method = "PyMuPDF"

                # If this page has no digital text, use OCR
                if not page_text:

                    pix = page.get_pixmap(
                        dpi=200,
                        alpha=False
                    )

                    image_content = pix.tobytes("png")

                    page_text = extract_text_from_image(
                        image_content
                    ).strip()

                    extraction_method = "Tesseract OCR"

                extraction_methods.add(extraction_method)

                # Extract native PDF tables where available. This preserves
                # row/column relationships that plain text extraction loses.
                page_tables = []
                try:
                    found_tables = page.find_tables()
                    for table in found_tables.tables:
                        rows = table.extract()
                        if rows and any(
                            any(str(cell or "").strip() for cell in row)
                            for row in rows
                        ):
                            page_tables.append(rows)
                            document_tables.append({
                                "page_number": page_index + 1,
                                "rows": rows,
                                "extraction_method": "PyMuPDF table extraction"
                            })
                except Exception:
                    # Table detection is best-effort; normal text/OCR remains usable.
                    page_tables = []

                # Store individual page information
                page_results.append({
                    "page_number": page_index + 1,
                    "extracted_text": page_text,
                    "extraction_method": extraction_method,
                    "tables": page_tables
                })

                # Keep page information in combined text
                combined_text_parts.append(
                    f"\n--- PAGE {page_index + 1} ---\n"
                    f"{page_text}"
                )

        finally:
            document.close()

        extracted_text = "\n".join(combined_text_parts)

        if not extracted_text.strip():
            raise ValueError(
                "No readable text found in PDF, even after OCR."
            )

        # Determine overall extraction method
        if len(extraction_methods) == 1:
            extraction_method = next(iter(extraction_methods))
        else:
            extraction_method = "PyMuPDF + Tesseract OCR"

        return {
            "filename": filename,
            "file_type": "PDF",
            "extraction_method": extraction_method,
            "total_pages": total_pages,
            "extracted_text": extracted_text,
            "pages": page_results,
            "tables": document_tables,
            "structured_data": None
        }

    # -------------------------
    # EXCEL PROCESSING
    # -------------------------

    elif extension in ["xlsx", "xls"]:

        excel_file = BytesIO(content)

        result = extract_excel_requirements(excel_file)

        extracted_text = json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )

        return {
            "filename": filename,
            "file_type": "Excel",
            "extraction_method": "Pandas",
            "total_pages": None,
            "extracted_text": extracted_text,
            "pages": [],
            "tables": [],
            "structured_data": result
        }

    # -------------------------
    # IMAGE PROCESSING
    # -------------------------

    elif extension in ["png", "jpg", "jpeg"]:

        extracted_text = extract_text_from_image(content)

        if not extracted_text.strip():
            raise ValueError(
                "No readable text found in image."
            )

        return {
            "filename": filename,
            "file_type": "Image",
            "extraction_method": "Tesseract OCR",
            "total_pages": None,
            "extracted_text": extracted_text,
            "pages": [],
            "tables": [],
            "structured_data": None
        }

    else:

        raise ValueError(
            f"Unsupported file format: {extension}"
        )
