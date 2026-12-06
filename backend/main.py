
from io import BytesIO

import pymupdf as fitz

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse

from services.tender_analysis_service import (
    analyze_complete_tender_pack
)

from services.requirement_extractor import (
    is_pump_tender,
    extract_pump_requirements,
    extract_bidding_conditions
)

from services.excel_extractor import extract_excel_requirements
from services.ocr_service import extract_text_using_ocr
from services.document_processor import process_document

from services.report_generator import (
    json_report_bytes,
    excel_report_bytes
)


# Initialize FastAPI application
app = FastAPI(
    title="TenderIQ API",
    description="AI-Powered Tender Requirement Analyzer",
    version="1.1.0"
)


# -------------------------
# CORS CONFIGURATION
# -------------------------
# Allow the Vite React frontend to communicate with this API.
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://tenderiq11.vercel.app",

    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------
# HOME API
# -------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to TenderIQ API!",
        "status": "Backend is running successfully"
    }


# -------------------------
# HEALTH CHECK API
# -------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# -------------------------
# SINGLE DOCUMENT UPLOAD API
# -------------------------

@app.post("/upload-document")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    filename = file.filename
    extension = filename.lower().rsplit(".", 1)[-1]

    if extension not in ["pdf", "xlsx", "xls"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, XLSX and XLS files are supported"
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    try:

        # PDF PROCESSING

        if extension == "pdf":

            document = fitz.open(
                stream=content,
                filetype="pdf"
            )

            extracted_text = ""

            for page in document:
                extracted_text += page.get_text() + "\n"

            total_pages = len(document)

            document.close()

            used_ocr = False

            if not extracted_text.strip():

                print("No selectable text found. Starting OCR...")

                extracted_text = extract_text_using_ocr(content)

                used_ocr = True

            if not extracted_text.strip():
                raise HTTPException(
                    status_code=422,
                    detail="No readable text found in the PDF, even after OCR."
                )

            if not is_pump_tender(extracted_text):
                raise HTTPException(
                    status_code=422,
                    detail="This document does not appear to be a pump tender."
                )

            pump_requirements = extract_pump_requirements(
                extracted_text
            )

            bidding_conditions = extract_bidding_conditions(
                extracted_text
            )

            return {
                "filename": filename,
                "file_type": "PDF",
                "total_pages": total_pages,
                "ocr_used": used_ocr,
                "pump_requirements": pump_requirements,
                "bidding_conditions": bidding_conditions
            }

        # EXCEL PROCESSING

        elif extension in ["xlsx", "xls"]:

            excel_file = BytesIO(content)

            result = extract_excel_requirements(
                excel_file
            )

            if not result["pump_requirements"]:
                raise HTTPException(
                    status_code=422,
                    detail="No pump specifications found in Excel file."
                )

            return {
                "filename": filename,
                "file_type": "Excel",
                "total_pages": None,
                "pump_requirements": result["pump_requirements"],
                "bidding_conditions": result["bidding_conditions"]
            }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )


# -------------------------
# MULTI-FILE TENDER PACK PROCESSING API
# -------------------------

@app.post("/upload-tender-pack")
async def upload_tender_pack(files: list[UploadFile] = File(...)):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one file."
        )

    supported_extensions = [
        "pdf", "xlsx", "xls", "png", "jpg", "jpeg"
    ]

    processed_documents = []

    for file in files:

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required."
            )

        filename = file.filename
        extension = filename.lower().rsplit(".", 1)[-1]

        if extension not in supported_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {filename}"
            )

        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"The file {filename} is empty."
            )

        try:

            result = process_document(
                filename,
                content
            )

            processed_documents.append(result)

        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail=f"Failed to process {filename}: {str(error)}"
            )

    return {
        "message": "Tender pack processed successfully!",
        "total_files": len(processed_documents),
        "documents": processed_documents
    }


# -------------------------
# COMPLETE TENDER ANALYSIS API
# -------------------------

@app.post("/analyze-tender-pack")
async def analyze_tender_pack_api(
    files: list[UploadFile] = File(...)
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one document."
        )

    allowed_extensions = [
        "pdf", "xlsx", "xls", "png", "jpg", "jpeg"
    ]

    processed_documents = []

    for uploaded_file in files:

        filename = uploaded_file.filename or "unknown"

        extension = filename.lower().rsplit(".", 1)[-1]

        if extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {filename}"
            )

        content = await uploaded_file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"The file {filename} is empty."
            )

        try:

            result = process_document(
                filename,
                content
            )

            processed_documents.append(result)

        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail=f"Could not process {filename}: {str(error)}"
            )

    try:

        report = analyze_complete_tender_pack(
            processed_documents
        )

        return {
            "message": "Tender analysis completed successfully!",
            "analysis": report
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Tender analysis failed: {str(error)}"
        )


# -------------------------
# DOWNLOAD TENDER ANALYSIS REPORT
# -------------------------

@app.post("/export-tender-pack")
async def export_tender_pack(
    files: list[UploadFile] = File(...),
    format: str = Query(
        default="xlsx",
        description="Report format: xlsx or json"
    )
):

    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one document."
        )

    report_format = format.lower().strip()

    if report_format not in ["xlsx", "json"]:
        raise HTTPException(
            status_code=400,
            detail="Unsupported report format. Choose xlsx or json."
        )

    allowed_extensions = [
        "pdf", "xlsx", "xls", "png", "jpg", "jpeg"
    ]

    processed_documents = []

    # Process all uploaded tender documents

    for uploaded_file in files:

        filename = uploaded_file.filename or "unknown"

        extension = filename.lower().rsplit(".", 1)[-1]

        if extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {filename}"
            )

        content = await uploaded_file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"The file {filename} is empty."
            )

        try:

            result = process_document(
                filename,
                content
            )

            processed_documents.append(result)

        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail=f"Could not process {filename}: {str(error)}"
            )

    # Analyze the complete tender pack

    try:

        report = analyze_complete_tender_pack(
            processed_documents
        )

        # Generate JSON report

        if report_format == "json":

            report_content = json_report_bytes(report)

            return StreamingResponse(
                BytesIO(report_content),
                media_type="application/json",
                headers={
                    "Content-Disposition":
                        'attachment; filename="TenderIQ_Report.json"'
                }
            )

        # Generate Excel report

        excel_content = excel_report_bytes(report)

        return StreamingResponse(
            excel_content,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                    'attachment; filename="TenderIQ_Report.xlsx"'
            }
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Report generation failed: {str(error)}"
        )
