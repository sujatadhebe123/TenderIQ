
from services.excel_extractor import extract_excel_requirements

result = extract_excel_requirements("sample_tender.xlsx")

print("\nEXCEL TRACEABILITY TEST")
print("=" * 50)

print("\nPUMP REQUIREMENTS")

for item in result["pump_requirements"]:
    print(item)

print("\nBIDDING CONDITIONS")

for item in result["bidding_conditions"]:
    print(item)
