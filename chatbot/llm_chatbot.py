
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

# A warning sign is ignored only when a negation comes directly before it
NEGATION = re.compile(
    r"(?<!\w)(no|not|without|don't have|do not have|don't feel|"
    r"مفيش|ما فيش|مافيش|معنديش|ماعنديش|مش عندي|مش حاسس ب|مش حاسه ب|"
    r"مش حاسة ب|لا يوجد|بدون|من غير)\s*(?<=[\sب])((any|a|اي|أي)\s+)?$"
)

ARABIC_LETTERS = re.compile(r"[\u0621-\u064A]")

EMERGENCY_MESSAGE = (
    "Your symptoms may indicate an emergency. "
    "Contact local emergency services immediately. "
    "Do not wait for chatbot recommendations."
)

EMERGENCY_MESSAGE_AR = (
    "الأعراض دي ممكن تكون حالة طوارئ. "
    "اتصل بالإسعاف (123 في مصر) أو روح أقرب طوارئ حالًا. "
    "متستناش ترشيح من الشات بوت."
)

COMMANDS = ["yes", "y", "no", "n", "continue", "end", "retry"]

hospitals = load_hospitals()
SPECIALTIES = get_supported_specialties(hospitals)


def check_emergency(complaint):
    """Detect predefined emergency warning signs."""

    if not isinstance(complaint, str):
        return False

    text = complaint.lower().replace("’", "'")

    matches = sorted(
        (match.start(), match.end())
        for pattern in EMERGENCY_PATTERNS
        for match in re.finditer(pattern, text)
    )

    negated_end = None

    for start, end in matches:

        # "no X or Y" / "مفيش X ولا Y" negates both
        chained = negated_end is not None and re.fullmatch(
            r"\s*(or|nor|ولا)\s+", text[negated_end:start]
        )

        if not (chained or NEGATION.search(text[:start])):
            return True

        negated_end = end

    return False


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
        self.awaiting_continue = False
        self.extended = False
        self.awaiting_retry = False
        self.arabic = False

    def _text(self, english, arabic):
        return arabic if self.arabic else english

    def _emergency(self):

        self.finished = True
        self.pending_specialty = None
        self.awaiting_continue = False
        self.awaiting_retry = False

        return {
            "status": "emergency",
            "message": self._text(EMERGENCY_MESSAGE, EMERGENCY_MESSAGE_AR)
        }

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

        # Remember the patient's language (button answers don't change it)
        if ARABIC_LETTERS.search(patient_message):
            self.arabic = True
        elif patient_message.lower() not in COMMANDS:
            self.arabic = False

        # Emergency detection BEFORE calling Gemini
        if check_emergency(patient_message):
            return self._emergency()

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
                "message": self._text("Please answer yes or no.", "جاوب بـ نعم أو لا.")
            }

        # Handle "try again or choose yourself?" after an AI failure
        if self.awaiting_retry:

            answer = patient_message.lower()

            if answer in ["retry", "yes", "y", "نعم", "أيوه", "اه", "حاول", "حاول تاني"]:
                self.awaiting_retry = False
                return self._ask_llm(self._last_complaint())

            if answer in ["end", "no", "n", "لا", "لأ", "انهي", "إنهاء", "انهاء"]:
                self.awaiting_retry = False
                self.finished = True

                return {
                    "status": "manual_selection",
                    "specialties": SPECIALTIES
                }

            return self._retry_question()

        # Handle "continue or choose yourself?" after the question limit
        if self.awaiting_continue:

            answer = patient_message.lower()

            if answer in ["continue", "yes", "y", "نعم", "أيوه", "اه", "كمل", "أكمل", "اكمل"]:

                self.awaiting_continue = False
                self.extended = True

                return self._ask_llm(self._last_complaint())

            if answer in ["end", "no", "n", "لا", "لأ", "انهي", "إنهاء", "انهاء"]:

                self.awaiting_continue = False
                self.finished = True

                return {
                    "status": "manual_selection",
                    "specialties": SPECIALTIES
                }

            return self._continue_question()

        # Save patient message
        self.history.append({
            "role": "patient",
            "content": patient_message
        })

        return self._ask_llm(patient_message)

    def _last_complaint(self):
        """The last complaint is already saved in the history."""
        return next(
            item["content"] for item in reversed(self.history)
            if item["role"] == "patient"
        )

    def _retry_question(self):

        self.awaiting_retry = True

        return {
            "status": "api_error",
            "message": self._text(
                "The AI assistant did not respond. "
                "Do you want to try again, or choose the specialty yourself?",
                "المساعد الذكي مردش. "
                "تحب تحاول تاني، ولا تختار التخصص بنفسك؟"
            )
        }

    def _continue_question(self):

        self.awaiting_continue = True

        return {
            "status": "awaiting_continue",
            "message": self._text(
                "I need more information to determine the specialty. "
                "Do you want to continue, or end the chat and choose it yourself?",
                "محتاج معلومات أكتر علشان أحدد التخصص. "
                "تحب تكمل المحادثة، ولا تنهيها وتختار التخصص بنفسك؟"
            )
        }

    def _ask_llm(self, patient_message):

        # After the limit the last answer is still analysed before asking
        at_limit = self.question_count >= MAX_QUESTIONS and not self.extended

        # Call Gemini
        result = get_llm_response(
            patient_complaint=patient_message,
            conversation_history=self.history,
            no_question_limit=self.extended or at_limit
        )

        status = result.get("status")

        if result.get("retryable"):
            return self._retry_question()

        # Could not decide (not an API failure), or limit reached:
        # ask the patient before leaving the chat
        if result.get("ai_unclear") or (at_limit and status == "question"):
            return self._continue_question()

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
                return self._continue_question()

            self.pending_specialty = specialty

            return {
                "status": "awaiting_confirmation",
                "specialty": specialty,
                "message": self._text(
                    "Do you agree with this suggested specialty?",
                    "موافق على التخصص المقترح؟"
                )
            }

        if status == "emergency":
            return self._emergency()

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
