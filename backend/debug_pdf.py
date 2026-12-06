
import fitz

pdf_path = "sample_tender.pdf"

document = fitz.open(pdf_path)

text = ""

for page in document:
    text += page.get_text() + "\n"

document.close()

print("EXTRACTED PDF TEXT:")
print("--------------------")
print(text)

keywords = [
    "pump type",
    "flow rate",
    "discharge",
    "head",
    "motor power",
    "pumping capacity",
    "technical specification",
    "tender"
]

print("\nKEYWORD MATCHES:")
matches = []

for keyword in keywords:
    if keyword in text.lower():
        matches.append(keyword)

print(matches)
print("\nTOTAL MATCHES:", len(matches))
print("VALID TENDER:", len(matches) >= 3)
