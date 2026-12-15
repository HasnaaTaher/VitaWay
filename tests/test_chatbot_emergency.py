
from chatbot.llm_chatbot import VitaWayChatbot


def test_emergency_cases():
    bot = VitaWayChatbot()

    emergency_cases = [
        "I have severe chest pain",
        "I cannot breathe",
        "I lost consciousness",
        "I have severe bleeding",
        "عندي ألم شديد في الصدر",
        "مش قادر أتنفس",
        "عندي نزيف شديد",
    ]

    for complaint in emergency_cases:
        bot.reset()

        result = bot.process_message(complaint)

        print("\nComplaint:", complaint)
        print("Result:", result["status"])

        assert result["status"] == "emergency"

    print("\nAll emergency tests passed!")


if __name__ == "__main__":
    test_emergency_cases()
