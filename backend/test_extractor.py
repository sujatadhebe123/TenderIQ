from services.requirement_extractor import (
    extract_pump_requirements,
    extract_bidding_conditions
)

sample_text = """
Pump Type: Centrifugal Pump
Flow Rate: 100 m3/hr
Head: 50 meters
Motor Power: 25 HP
Material: Stainless Steel

Bidding Conditions:
1. Minimum 3 years of experience.
2. Valid GST registration is mandatory.
3. Bidder must submit technical documents.
4. EMD payment is required.
"""

requirements = extract_pump_requirements(sample_text)
conditions = extract_bidding_conditions(sample_text)

print("PUMP REQUIREMENTS:")
print(requirements)

print("\nBIDDING CONDITIONS:")
print(conditions)