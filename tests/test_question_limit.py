
from unittest.mock import patch
from chatbot.llm_chatbot import VitaWayChatbot


def fake_question(*args, **kwargs):
    return {
        "status": "question",
        "question": "Can you describe your symptoms more?",
        "specialty": None,
        "reason": None
    }


def test_max_three_questions():
    bot = VitaWayChatbot()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=fake_question
    ):

        for i in range(3):
            result = bot.process_message(
                "I have stomach discomfort"
            )

            print(f"Question {i + 1}:", result["status"])

            assert result["status"] == "question"

        # Fourth attempt must not generate another question
        result = bot.process_message(
            "I still feel uncomfortable"
        )

        print("After limit:", result["status"])

        assert result["status"] == "manual_selection"
        assert bot.question_count == 3

    print("\nQuestion limit test passed!")


if __name__ == "__main__":
    test_max_three_questions()
