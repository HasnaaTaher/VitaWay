
from hospital.hospital_database import (
    load_hospitals,
    get_supported_specialties,
    filter_hospitals
)

hospitals = load_hospitals()

specialties = get_supported_specialties(hospitals)

print("Total hospitals:", len(hospitals))
print("Total specialties:", len(specialties))

print("\nHospital availability:")

available_count = sum(
    1 for h in hospitals if h["is_available"]
)

unavailable_count = len(hospitals) - available_count

print("Available:", available_count)
print("Unavailable:", unavailable_count)

print("\nTesting specialty filtering:")

for specialty in specialties:
    results = filter_hospitals(hospitals, specialty)

    print(f"{specialty}: {len(results)} available hospitals")

    assert all(h["is_available"] for h in results)
    assert all(
        specialty in h["specialties"] for h in results
    )

print("\nAll specialty tests passed!")
