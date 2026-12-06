
from services.bidding_condition_analyzer import (
    analyze_bidding_conditions
)


test_conditions = [

    {
        "condition": "Minimum 3 years of experience.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Valid GST registration is mandatory.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "EMD payment is required.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Technical documents must be submitted.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Delivery must be completed within 90 days.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Payment will be released after inspection.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Penalty will apply for delayed delivery.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Warranty period is 24 months.",
        "source": "sample_tender.pdf"
    },

    {
        "condition": "Bid submission deadline is 15 January 2027.",
        "source": "sample_tender.pdf"
    }
]


result = analyze_bidding_conditions(test_conditions)


print("\nBIDDING CONDITION ANALYSIS")
print("=" * 55)

print("Total Conditions:", result["total_conditions"])

print("Critical Conditions:", result["critical_conditions"])

print("Review Required:", result["review_required"])


for item in result["conditions"]:

    print("\nCondition:", item["condition"])

    print("Category:", item["category"])

    print("Priority:", item["priority"])

    print("Reason:", item["priority_reason"])

    print("Source:", item["source"])
