
from unittest.mock import patch
from chatbot.llm_chatbot import VitaWayChatbot


def fake_recommendation(*args, **kwargs):
    return {
        "status": "recommendation",
        "question": None,
        "specialty": "cardiology",
        "reason": "Test recommendation"
    }


def test_chatbot_hospital_integration():

    bot = VitaWayChatbot()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=fake_recommendation
    ):

        # Patient complaint
        result = bot.process_message(
            "I have chest discomfort"
        )

        assert result["status"] == "awaiting_confirmation"

        print("Suggested specialty:", result["specialty"])

        # Patient confirms
        result = bot.process_message("yes")

        print("Final status:", result["status"])
        print("Specialty:", result["specialty"])

        hospital_result = result["hospital_result"]

        print("Hospital search:", hospital_result["status"])
        print("Hospitals found:", hospital_result.get("count", 0))

        assert result["status"] == "confirmed"
        assert hospital_result["status"] == "success"
        assert hospital_result["count"] > 0

    print("\nChatbot-Hospital integration passed!")


if __name__ == "__main__":
    test_chatbot_hospital_integration()
