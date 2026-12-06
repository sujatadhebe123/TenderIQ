
def build_tender_context(processed_documents):

    documents = []
    combined_text_parts = []

    for document in processed_documents:

        filename = document.get("filename", "Unknown")
        file_type = document.get("file_type", "Unknown")
        extraction_method = document.get(
            "extraction_method", "Unknown"
        )

        extracted_text = document.get("extracted_text", "")
        structured_data = document.get("structured_data")
        pages = document.get("pages", [])

        document_info = {
            "filename": filename,
            "file_type": file_type,
            "extraction_method": extraction_method,
            "extracted_text": extracted_text,
            "pages": pages,
            # Preserve native PDF tables so the requirement analyzer can
            # read pump-tagged quantity schedules and other structured rows.
            "tables": document.get("tables", []) or [],
            "structured_data": structured_data
        }

        documents.append(document_info)

        document_section = f"""
========================================
SOURCE DOCUMENT: {filename}
FILE TYPE: {file_type}
EXTRACTION METHOD: {extraction_method}
========================================

{extracted_text}
"""

        combined_text_parts.append(document_section)

    combined_text = "\n".join(combined_text_parts)

    return {
        "total_documents": len(documents),
        "documents": documents,
        "combined_text": combined_text
    }
