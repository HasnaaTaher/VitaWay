
from chatbot.llm_chatbot import VitaWayChatbot


def test_normal_complaint():
    bot = VitaWayChatbot()

    complaints = [
        "I have been experiencing stomach pain for two days.",
        "عندي وجع في بطني ومش عارف سببه"
    ]

    for complaint in complaints:
        bot.reset()

        print("\nPatient:", complaint)

        result = bot.process_message(complaint)

        print("Chatbot response:", result)

        assert result["status"] in [
            "question",
            "recommendation",
            "manual_selection",
            "api_error",
            "awaiting_continue",
            "emergency"
        ]

        if result["status"] == "recommendation":
            print("Suggested specialty:", result["specialty"])

    print("\nNormal complaint tests completed!")


if __name__ == "__main__":
    test_normal_complaint()
