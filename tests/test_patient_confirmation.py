
from unittest.mock import patch
from chatbot.llm_chatbot import VitaWayChatbot


def fake_recommendation(*args, **kwargs):
    return {
        "status": "recommendation",
        "question": None,
        "specialty": "cardiology",
        "reason": "Test recommendation"
    }


def test_patient_confirmation():

    bot = VitaWayChatbot()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=fake_recommendation
    ):

        result = bot.process_message(
            "I have chest discomfort"
        )

        print("First result:", result)

        assert result["status"] == "awaiting_confirmation"

        result = bot.process_message("yes")

        print("Confirmation:", result)

        assert result["status"] == "confirmed"
        assert result["specialty"] == "cardiology"

    print("\nPatient confirmation test passed!")


if __name__ == "__main__":
    test_patient_confirmation()
