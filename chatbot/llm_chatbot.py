
import re

from hospital.hospital_selection import HospitalSelector
from chatbot.llm_integration import get_llm_response
from hospital.hospital_database import (
    load_hospitals,
    get_supported_specialties
)

MAX_QUESTIONS = 3

EMERGENCY_PATTERNS = [

    r"\b(severe chest pain|chest pain|chest pressure)\b",
    r"\b(cannot breathe|can't breathe|difficulty breathing|shortness of breath)\b",
    r"\b(unconscious|lost consciousness|loss of consciousness)\b",
    r"\b(passed out|fainted|not responding)\b",
    r"\b(severe bleeding|uncontrolled bleeding|heavy bleeding)\b",
    r"\b(stroke|face drooping|sudden weakness)\b",
    r"\b(seizure|convulsion)\b",
    r"\b(severe allergic reaction|anaphylaxis)\b",


    r"[أا]لم (شديد )?(في|ف) ال(صدر|قلب)",
    r"وجع (شديد )?(في|ف) ال(صدر|قلب)",
    r"ضغط (في|ف) الصدر",
    r"مش (قادر|عارف)[ةه]? [أا]تنفس",
    r"مش بعرف [أا]تنفس",
    r"صعوبة (في |ف )?التنفس",
    r"ضيق (في |ف )?(ال)?(تنفس|نفس)",
    r"فقدان الوعي",
    r"فقد(ت|ان)? الوعي",
    r"مغم[ىي] عليا",
    r"[أا]غم[ىي] عليا",
    r"إغماء",
    r"نزيف شديد",
    r"نزيف لا يتوقف",
    r"نزيف مش بيقف",
    r"[أا]عراض جلطة",
    r"اعوجاج (ال)?وجه",
    r"تشنجات",
    r"حساسية شديدة",
]

hospitals = load_hospitals()
SPECIALTIES = get_supported_specialties(hospitals)


def check_emergency(complaint):
    """Detect predefined emergency warning signs."""

    if not isinstance(complaint, str):
        return False

    text = complaint.lower()

    return any(
        re.search(pattern, text)
        for pattern in EMERGENCY_PATTERNS
    )


class VitaWayChatbot:

    def __init__(self):
        self.hospital_selector = HospitalSelector()
        self.reset()

    def reset(self):
        """Start a fresh conversation."""

        self.history = []
        self.question_count = 0
        self.finished = False
        self.pending_specialty = None

    def process_message(self, patient_message):

        if self.finished:
            return {
                "status": "finished",
                "message": "Please start a new conversation."
            }

        if not isinstance(patient_message, str) or not patient_message.strip():
            return {
                "status": "error",
                "message": "Please enter your complaint."
            }

        patient_message = patient_message.strip()

        # Emergency detection BEFORE calling Gemini
        if check_emergency(patient_message):

            self.finished = True
            self.pending_specialty = None

            return {
                "status": "emergency",
                "message": (
                    "Your symptoms may indicate an emergency. "
                    "Contact local emergency services immediately. "
                    "Do not wait for chatbot recommendations."
                )
            }

        # Handle patient confirmation
        if self.pending_specialty:

            answer = patient_message.lower()

            if answer in ["yes", "y", "نعم", "أيوه", "اه", "موافق"]:

                specialty = self.pending_specialty
                self.pending_specialty = None
                self.finished = True

                hospital_result = self.hospital_selector.search_by_specialty(
                    specialty
                )

                return {
                    "status": "confirmed",
                    "specialty": specialty,
                    "hospital_result": hospital_result
                }

            if answer in ["no", "n", "لا", "لأ", "مش موافق"]:

                self.pending_specialty = None
                self.finished = True

                return {
                    "status": "manual_selection",
                    "specialties": SPECIALTIES,
                    "message": "Please choose a specialty manually."
                }

            return {
                "status": "awaiting_confirmation",
                "specialty": self.pending_specialty,
                "message": "Please answer yes or no."
            }

        # Save patient message
        self.history.append({
            "role": "patient",
            "content": patient_message
        })

        # Maximum clarification questions
        if self.question_count >= MAX_QUESTIONS:
            self.finished = True

            return {
                "status": "manual_selection",
                "specialties": SPECIALTIES,
                "message": (
                    "I could not determine the specialty from your answers."
                )
            }

        # Call Gemini
        result = get_llm_response(
            patient_complaint=patient_message,
            conversation_history=self.history
        )

        status = result.get("status")

        if status == "question":

            self.question_count += 1

            self.history.append({
                "role": "assistant",
                "content": result["question"]
            })

            return result

        if status == "recommendation":

            specialty = result.get("specialty")

            if specialty not in SPECIALTIES:
                self.finished = True

                return {
                    "status": "manual_selection",
                    "specialties": SPECIALTIES
                }

            self.pending_specialty = specialty

            return {
                "status": "awaiting_confirmation",
                "specialty": specialty,
                "message": "Do you agree with this suggested specialty?"
            }

        if status == "emergency":

            self.finished = True

            return {
                "status": "emergency",
                "message": (
                    "Your symptoms may indicate an emergency. "
                    "Contact local emergency services immediately."
                )
            }

        # API failure or invalid response
        self.finished = True

        return {
            "status": "manual_selection",
            "specialties": SPECIALTIES,
            "message": result.get(
                "reason",
                "Please choose a specialty manually."
            )
        }
