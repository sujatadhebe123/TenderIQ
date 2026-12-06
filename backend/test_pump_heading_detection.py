from services.requirement_analyzer import detect_pump_heading

test_cases = [
    "Raw Water Pump",
    "Clear Water Pump",
    "Sludge Pump",
    "Centrifugal Pump",
    "Pump Type: Centrifugal Pump",
    "Pump No. 1",
    "Pump Number 2",
    "P-101",
]

print("\nPUMP HEADING DETECTION TEST\n")

for heading in test_cases:
    result = detect_pump_heading(heading)
    print(f"Input: {heading}")
    print(f"Output: {result}")
    print("-" * 40)