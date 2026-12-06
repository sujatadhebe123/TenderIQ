
import pymupdf as fitz
import pytesseract

from PIL import Image
from io import BytesIO


# Configure Tesseract executable
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_using_ocr(pdf_content):

    document = fitz.open(
        stream=pdf_content,
        filetype="pdf"
    )

    extracted_text = ""

    try:
        for page in document:

            # Convert PDF page into an image
            pix = page.get_pixmap(
                dpi=200,
                alpha=False
            )

            image_bytes = pix.tobytes("png")

            image = Image.open(
                BytesIO(image_bytes)
            )

            # Recognize text using Tesseract
            page_text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

            extracted_text += page_text + "\n"

    finally:
        document.close()

    return extracted_text


def extract_text_from_image(image_content):

    # Read image from uploaded bytes
    image = Image.open(
        BytesIO(image_content)
    )

    # Convert image to RGB
    image = image.convert("RGB")

    # Extract text using Tesseract OCR
    extracted_text = pytesseract.image_to_string(
        image,
        lang="eng"
    )

    return extracted_text