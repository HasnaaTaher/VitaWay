import pytest

from chatbot.llm_chatbot import VitaWayChatbot, check_emergency


@pytest.mark.parametrize("text", [
    "I have no chest pain", "no chest pain or shortness of breath",
    "I don't have any difficulty breathing", "مفيش ضيق في التنفس",
    "معنديش وجع في الصدر ولا ضيق تنفس", "مش حاسس بضيق في التنفس",
])
def test_negated_symptoms_are_not_emergencies(text):
    assert not check_emergency(text)


@pytest.mark.parametrize("text", [
    "chest pain", "no, chest pain", "no fever but chest pain",
    "no chest pain but I can't breathe", "مفيش سخونية بس عندي ضيق تنفس",
    "لا، ضيق في التنفس", "مش قادر اتنفس", "نزيف مش بيقف",
])
def test_real_warning_signs_still_detected(text):
    assert check_emergency(text)


def test_emergency_message_follows_language():
    assert "الإسعاف" in VitaWayChatbot().process_message("مش قادر اتنفس")["message"]
    assert "emergency" in VitaWayChatbot().process_message("chest pain")["message"]
