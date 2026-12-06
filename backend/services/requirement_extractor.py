
import re


def is_pump_tender(text):
    """
    Basic validation to check whether the document
    appears to be a pump tender.
    """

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

    text = text.lower()

    matches = sum(
        1 for keyword in keywords
        if keyword in text
    )

    return matches >= 3


def extract_pump_requirements(text):
    """
    Extract pump specifications from tender text.
    """

    patterns = {
        "pump_type": r"Pump Type\s*:\s*(.+)",
        "flow_rate": r"Flow Rate\s*:\s*(.+)",
        "head": r"Head\s*:\s*(.+)",
        "motor_power": r"Motor Power\s*:\s*(.+)",
        "material": r"Material\s*:\s*(.+)"
    }

    requirements = {}

    for field, pattern in patterns.items():

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            requirements[field] = match.group(1).strip()
        else:
            requirements[field] = None

    return requirements


def extract_bidding_conditions(text):
    """
    Extract lines containing bidding-related keywords.
    """

    conditions = []

    keywords = [
        "experience",
        "GST",
        "EMD",
        "technical documents",
        "registration",
        "bidder",
        "payment"
    ]

    lines = text.split("\n")

    for line in lines:

        line = line.strip()

        if any(
            keyword.lower() in line.lower()
            for keyword in keywords
        ):

            conditions.append(line)

    return conditions
