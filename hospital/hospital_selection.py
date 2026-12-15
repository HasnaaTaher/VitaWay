
from hospital.hospital_database import (
    load_hospitals,
    filter_hospitals,
    get_supported_specialties
)


class HospitalSelector:
    """Find hospitals based on the patient's confirmed specialty."""

    def __init__(self, hospitals=None):
        self.hospitals = hospitals if hospitals is not None else load_hospitals()
        self.specialties = get_supported_specialties(self.hospitals)

    def search_by_specialty(self, specialty):
        """
        Search for available hospitals offering
        the confirmed specialty.
        """

        if not isinstance(specialty, str) or not specialty.strip():
            return {
                "status": "error",
                "message": "Invalid specialty."
            }

        if specialty not in self.specialties:
            return {
                "status": "error",
                "message": "Specialty is not supported."
            }

        results = filter_hospitals(
            self.hospitals,
            specialty,
            only_available=True
        )

        if not results:
            return {
                "status": "no_results",
                "specialty": specialty,
                "hospitals": [],
                "message": "No available hospitals found for this specialty."
            }

        return {
            "status": "success",
            "specialty": specialty,
            "count": len(results),
            "hospitals": results
        }


if __name__ == "__main__":
    selector = HospitalSelector()

    print("Available specialties:")
    for specialty in selector.specialties:
        print("-", specialty)

    print("\nTesting cardiology:")
    result = selector.search_by_specialty("cardiology")

    print("Status:", result["status"])
    print("Hospitals found:", result.get("count", 0))

    for hospital in result.get("hospitals", []):
        print("-", hospital["name"])
