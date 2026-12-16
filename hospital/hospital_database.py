"""Hospital database for VitaWay: loading, validation and filtering.

CSV columns:
    hospital_id,name,latitude,longitude,specialties,is_available,node_id

"specialties" is a pipe-separated list (for example cardiology|orthopedics) and
"is_available" is true or false. To use another area, provide another CSV file
with the same columns.

IMPORTANT (Version 1): the sample hospitals are fictional demo records.
Availability is a stored value, not live information from any hospital.
"""

import csv
import math
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

HOSPITAL_FIELDS = (
    "hospital_id", "name", "latitude", "longitude",
    "specialties", "is_available", "node_id",
)


def load_hospitals(filepath="data/hospitals.csv", valid_node_ids=None):
    """Load hospitals from a CSV file and return a validated list of dictionaries.

    Pass the road network's node ids as valid_node_ids to also check that every
    hospital is linked to a real node. Raises ValueError if the data is invalid.
    """
    path = Path(filepath)
    if not path.is_absolute() and not path.exists():
        path = PROJECT_ROOT / path  # lets the program run from any folder

    hospitals = []
    # utf-8-sig also accepts files saved by Excel.
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        missing = [name for name in HOSPITAL_FIELDS if name not in columns]
        if missing:
            raise ValueError(f"Hospital file is missing column(s): {', '.join(missing)}")

        for row in reader:
            hospitals.append(_parse_row(row, reader.line_num))

    validate_hospitals(hospitals, valid_node_ids)
    return hospitals


def validate_hospitals(hospitals, valid_node_ids=None):
    """Check hospital records. Raises ValueError on the first problem found."""
    if not isinstance(hospitals, list) or not hospitals:
        raise ValueError("The hospital list is empty.")

    node_ids = None if valid_node_ids is None else set(valid_node_ids)
    seen_ids = set()

    for hospital in hospitals:
        _validate_record(hospital)
        hospital_id = hospital["hospital_id"]
        if hospital_id in seen_ids:
            raise ValueError(f"Duplicate hospital_id: {hospital_id}")
        seen_ids.add(hospital_id)
        if node_ids is not None and hospital["node_id"] not in node_ids:
            raise ValueError(f"{hospital_id}: unknown node_id {hospital['node_id']}")


def filter_hospitals(hospitals, specialty, only_available=True):
    """Return the hospitals that offer a specialty (an empty list if none do).

    Matching ignores capital letters and extra spaces, so " Internal Medicine "
    matches "internal_medicine". By default unavailable hospitals are left out.
    """
    if not isinstance(specialty, str):
        return []
    wanted = _normalize(specialty)
    return [
        hospital for hospital in hospitals
        if wanted in [_normalize(s) for s in hospital["specialties"]]
        and (hospital["is_available"] or not only_available)
    ]


def get_supported_specialties(hospitals):
    """Return the sorted, unique specialties found in the database.

    Unavailable hospitals are included: the specialty is known to the system even
    if nobody can currently provide it. Use this to check the chatbot's output.
    """
    return sorted({_normalize(s) for hospital in hospitals for s in hospital["specialties"]})


def get_hospital_by_id(hospitals, hospital_id):
    """Return the hospital with this id, or None if it does not exist."""
    for hospital in hospitals:
        if hospital["hospital_id"] == hospital_id:
            return hospital
    return None


def _parse_row(row, line):
    """Turn one CSV row (all text) into a hospital dictionary."""
    if None in row:
        raise ValueError(f"Line {line}: too many values (check for extra commas).")
    text = {key: (row[key] or "").strip() for key in HOSPITAL_FIELDS}

    try:
        latitude = float(text["latitude"])
        longitude = float(text["longitude"])
    except ValueError:
        raise ValueError(f"Line {line}: latitude and longitude must be numbers.")

    available = text["is_available"].lower()
    if available not in ("true", "false"):
        raise ValueError(f"Line {line}: is_available must be true or false.")

    # dict.fromkeys removes repeated names and keeps their order.
    names = [_normalize(part) for part in text["specialties"].split("|")]

    return {
        "hospital_id": text["hospital_id"],
        "name": text["name"],
        "latitude": latitude,
        "longitude": longitude,
        "specialties": list(dict.fromkeys(name for name in names if name)),
        "is_available": available == "true",
        "node_id": text["node_id"],
    }


def _validate_record(hospital):
    """Check the fields of a single hospital."""
    if not isinstance(hospital, dict):
        raise ValueError("Every hospital must be a dictionary.")
    missing = [key for key in HOSPITAL_FIELDS if key not in hospital]
    if missing:
        raise ValueError(f"Hospital record is missing field(s): {', '.join(missing)}")

    for key in ("hospital_id", "name", "node_id"):
        if not _is_text(hospital[key]):
            raise ValueError(f"{key} must be non-empty text: {hospital}")

    hospital_id = hospital["hospital_id"]
    _check_coordinate(hospital, "latitude", 90)
    _check_coordinate(hospital, "longitude", 180)

    specialties = hospital["specialties"]
    if (not isinstance(specialties, list) or not specialties
            or not all(_is_text(s) for s in specialties)):
        raise ValueError(f"{hospital_id}: specialties must be a non-empty list of names.")

    if not isinstance(hospital["is_available"], bool):
        raise ValueError(f"{hospital_id}: is_available must be True or False.")


def _check_coordinate(hospital, key, limit):
    value = hospital[key]
    if (not isinstance(value, (int, float)) or isinstance(value, bool)
            or not math.isfinite(value) or not -limit <= value <= limit):
        raise ValueError(f"{hospital['hospital_id']}: bad {key} {value!r}")


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _normalize(text):
    """'  Internal   Medicine ' -> 'internal_medicine'."""
    return "_".join(text.split()).lower()
