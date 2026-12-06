
from services.conflict_detector import detect_conflicts


sample_requirements = [

    # Pump 1: Quantity conflict
    {
        "pump_id": "Pump 1",
        "field": "quantity",
        "value": "2 Nos",
        "source": "tender.pdf",
        "page_number": 2
    },
    {
        "pump_id": "Pump 1",
        "field": "quantity",
        "value": "3 Nos",
        "source": "annexure.pdf",
        "page_number": 4
    },

    # Pump 2: Consistent working quantity
    {
        "pump_id": "Pump 2",
        "field": "working_quantity",
        "value": "1",
        "source": "tender.pdf",
        "page_number": 3
    },
    {
        "pump_id": "Pump 2",
        "field": "working_quantity",
        "value": "1",
        "source": "annexure.pdf",
        "page_number": 5
    },

    # Pump 2: Standby quantity conflict
    {
        "pump_id": "Pump 2",
        "field": "standby_quantity",
        "value": "1",
        "source": "tender.pdf",
        "page_number": 3
    },
    {
        "pump_id": "Pump 2",
        "field": "standby_quantity",
        "value": "2",
        "source": "annexure.pdf",
        "page_number": 5
    },

    # Document-level total quantity discrepancy
    {
        "pump_id": None,
        "field": "total_quantity",
        "value": "5",
        "source": "tender.pdf",
        "page_number": 1
    },
    {
        "pump_id": None,
        "field": "total_quantity",
        "value": "6",
        "source": "annexure.pdf",
        "page_number": 2
    }
]


result = detect_conflicts(sample_requirements)


print("\nQUANTITY CONFLICT DETECTION TEST")
print("=" * 55)

print("\nCONFIRMED CONFLICTS:")

for conflict in result["conflicts"]:

    print(
        conflict["pump_id"],
        "|",
        conflict["field"]
    )

    for item in conflict["different_values"]:

        print("Value:", item["value"])
        print("Sources:", item["sources"])


print("\nPOTENTIAL DISCREPANCIES:")

for discrepancy in result["unresolved_discrepancies"]:

    print("Field:", discrepancy["field"])

    for item in discrepancy["different_values"]:

        print("Value:", item["value"])
        print("Sources:", item["sources"])


print("\nCONSISTENT REQUIREMENTS:")

for item in result["consistent_requirements"]:

    print(
        item["pump_id"],
        item["field"],
        item["value"]
    )


print("\nSUMMARY")
print("Confirmed conflicts:", result["total_conflicts"])
print(
    "Potential discrepancies:",
    result["total_unresolved_discrepancies"]
)
print(
    "Consistent requirements:",
    result["total_consistent_requirements"]
)
