"""English + Arabic names for the specialties shown by the chatbot."""

ARABIC_NAMES = {
    "cardiology": "أمراض القلب",
    "dermatology": "الأمراض الجلدية",
    "ent": "الأنف والأذن والحنجرة",
    "general_surgery": "الجراحة العامة",
    "gynecology": "أمراض النساء",
    "internal_medicine": "الباطنة",
    "nephrology": "أمراض الكلى",
    "neurology": "المخ والأعصاب",
    "obstetrics": "التوليد",
    "oncology": "الأورام",
    "ophthalmology": "طب وجراحة العيون",
    "orthopedics": "العظام",
    "pediatrics": "طب الأطفال",
    "psychiatry": "الطب النفسي",
    "pulmonology": "الأمراض الصدرية",
    "urology": "المسالك البولية",
    "gastroenterology": "الجهاز الهضمي",
    "endocrinology": "الغدد الصماء",
}


def bilingual_name(specialty):
    """'internal_medicine' -> 'Internal Medicine - الباطنة'."""
    english = "ENT" if specialty == "ent" else specialty.replace("_", " ").title()
    arabic = ARABIC_NAMES.get(specialty)
    return f"{english} - {arabic}" if arabic else english
