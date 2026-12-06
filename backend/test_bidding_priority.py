
from services.bidding_condition_analyzer import (
    classify_category,
    classify_priority
)




test_conditions = [
    "Minimum 3 years of experience",
    "Minimum experience of 5 years",
    "At least 2 years of experience",
    "Bidder must have 3 years of experience",
    "EMD must be submitted",
    "Warranty period of 2 years",
    "Office address and contact details",
    "experience: Minimum 3 years"
]

for condition in test_conditions:

    category = classify_category(condition)

    result = classify_priority(condition, category)

    print("\nCondition:", condition)
    print("Category:", category)
    print("Priority:", result["priority"])
    print("Reason:", result["reason"])
