
from unittest.mock import patch
from chatbot.llm_chatbot import VitaWayChatbot


def test_api_failure_fallback():

    bot = VitaWayChatbot()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        return_value={
            "status": "manual_selection",
            "question": None,
            "specialty": None,
            "reason": "API unavailable"
        }
    ):

        result = bot.process_message(
            "I have a headache"
        )

        print("Result:", result)

        assert result["status"] == "manual_selection"
        assert len(result["specialties"]) == 12

    print("\nAPI fallback test passed!")


def test_manual_specialty_search():

    bot = VitaWayChatbot()

    result = bot.hospital_selector.search_by_specialty(
        "cardiology"
    )

    print("\nManual search:", result["status"])

    assert result["status"] == "success"

    print("Manual specialty search passed!")


if __name__ == "__main__":
    test_api_failure_fallback()
    test_manual_specialty_search()
