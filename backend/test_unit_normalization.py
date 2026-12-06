
from services.conflict_detector import detect_conflicts

def create_record(field, value, source):

    return {
        "pump_id": "Raw Water Pump",
        "field": field,
        "value": value,
        "source": source,
        "page_number": 1,
        "sheet_name": None,
        "row_number": None,
        "extraction_method": "Test"
    }

def run_test(field, value1, value2, expected_conflicts):

    records = [
        create_record(field, value1, "Document_A.pdf"),
        create_record(field, value2, "Document_B.pdf")
    ]

    result = detect_conflicts(records)

    actual = result["total_conflicts"]

    print(f"\nField: {field}")
    print(f"Value 1: {value1}")
    print(f"Value 2: {value2}")
    print(f"Expected conflicts: {expected_conflicts}")
    print(f"Actual conflicts: {actual}")

    assert actual == expected_conflicts

    if expected_conflicts == 0:

        assert result["total_consistent_requirements"] == 1

        print("RESULT: Equivalent values - PASSED")

    else:

        assert len(result["conflicts"]) == 1

        print("RESULT: Different values - PASSED")

# ==========================================
# TEST 1: FLOW RATE EQUIVALENCE
# ==========================================

run_test(
    "flow_rate",
    "1000 L/min",
    "60 m3/hr",
    0
)

# ==========================================
# TEST 2: HEAD EQUIVALENCE
# ==========================================

run_test(
    "head",
    "50 m",
    "164.042 ft",
    0
)

# ==========================================
# TEST 3: PRESSURE EQUIVALENCE
# ==========================================

run_test(
    "pressure",
    "10 bar",
    "1000 kPa",
    0
)

# ==========================================
# TEST 4: MOTOR POWER EQUIVALENCE
# ==========================================

run_test(
    "motor_power",
    "10 HP",
    "7.457 kW",
    0
)

# ==========================================
# TEST 5: ACTUAL FLOW RATE CONFLICT
# ==========================================

run_test(
    "flow_rate",
    "100 m3/hr",
    "120 m3/hr",
    1
)

# ==========================================
# TEST 6: ACTUAL PRESSURE CONFLICT
# ==========================================

run_test(
    "pressure",
    "10 bar",
    "15 bar",
    1
)

print("\n" + "=" * 55)
print("ALL UNIT NORMALIZATION TESTS PASSED!")