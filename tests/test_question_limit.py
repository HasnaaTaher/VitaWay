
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

        assert result["status"] == "awaiting_continue"
        assert bot.question_count == 3

        # Continue: questions go on
        assert bot.process_message("continue")["status"] == "question"
        assert bot.process_message("still unclear")["status"] == "question"
        assert bot.question_count == 5


def test_end_after_limit():
    bot = VitaWayChatbot()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=fake_question
    ):
        for _ in range(4):
            bot.process_message("I have stomach discomfort")

        assert bot.process_message("end")["status"] == "manual_selection"
        assert bot.finished

    print("\nQuestion limit test passed!")


if __name__ == "__main__":
    test_max_three_questions()


def test_last_answer_is_analysed_before_asking_to_continue():
    bot = VitaWayChatbot()
    recommendation = {"status": "recommendation", "specialty": "cardiology"}
    question = fake_question()

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=[question, question, question, recommendation]
    ):
        for _ in range(4):
            result = bot.process_message("I feel unwell")

        assert result["status"] == "awaiting_confirmation"


def test_unclear_before_limit_asks_to_continue():
    bot = VitaWayChatbot()
    unclear = {"status": "manual_selection", "ai_unclear": True}

    with patch("chatbot.llm_chatbot.get_llm_response", return_value=unclear):
        result = bot.process_message("I feel unwell")

    assert result["status"] == "awaiting_continue"
    assert not bot.finished


def test_api_failure_offers_retry():
    bot = VitaWayChatbot()
    failure = {"status": "manual_selection", "retryable": True}

    with patch(
        "chatbot.llm_chatbot.get_llm_response",
        side_effect=[failure, fake_question()]
    ):
        assert bot.process_message("I feel unwell")["status"] == "api_error"
        assert bot.process_message("retry")["status"] == "question"
