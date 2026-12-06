
from services.bidding_condition_analyzer import (
    analyze_bidding_conditions
)


test_conditions = [

    {
        "condition": "1. Minimum 3 years of experience.",
        "source": "Tender.pdf",
        "page_number": 1
    },

    {
        "condition": "experience: Minimum 3 years",
        "source": "BOQ.xlsx",
        "sheet_name": "Conditions",
        "row_number": 2
    },

    {
        "condition": "Valid GST registration is mandatory.",
        "source": "Tender.pdf",
        "page_number": 2
    },

    {
        "condition": "GST registration: Mandatory",
        "source": "Annexure.pdf",
        "page_number": 1
    },

    {
        "condition": "EMD payment is required.",
        "source": "Tender.pdf",
        "page_number": 3
    },

    {
        "condition": "EMD: Rs. 50,000",
        "source": "BOQ.xlsx",
        "sheet_name": "Conditions",
        "row_number": 3
    },

    {
        "condition": "Warranty: 24 months",
        "source": "BOQ.xlsx",
        "sheet_name": "Conditions",
        "row_number": 4
    }

]


report = analyze_bidding_conditions(test_conditions)


print("\nBIDDING DUPLICATE DETECTION TEST")
print("=" * 55)

print(
    "Total Conditions:",
    report["total_conditions"]
)

print(
    "Unique Conditions:",
    report["unique_condition_count"]
)

duplicate_report = report["duplicate_analysis"]

print(
    "Duplicate Groups:",
    duplicate_report["total_duplicate_groups"]
)

print(
    "Duplicate Occurrences:",
    duplicate_report["duplicate_occurrences"]
)


print("\nDUPLICATE DETAILS")

for group in duplicate_report["duplicate_groups"]:

    print("\nDuplicate Key:", group["duplicate_key"])

    print("Occurrences:", group["occurrence_count"])

    print("Conditions:", group["conditions"])

    print("Sources:", group["sources"])

    print("Locations:")

    for location in group["source_locations"]:

        print(location)


print("\nPRIORITY SUMMARY")

for priority, count in report["priority_summary"].items():

    print(priority, ":", count)


print("\nTEST COMPLETED")
print("=" * 55)
