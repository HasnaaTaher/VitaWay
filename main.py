
from chatbot.llm_chatbot import VitaWayChatbot


def display_hospitals(hospital_result):

    status = hospital_result.get("status")

    if status == "success":
        print("\nAvailable hospitals:")

        for hospital in hospital_result["hospitals"]:
            print(f"- {hospital['name']}")

        print(f"\nTotal hospitals found: {hospital_result['count']}")

    elif status == "no_results":
        print("\nNo available hospitals found for this specialty.")

    else:
        print("\nHospital search failed.")
        print(hospital_result.get("message", "Unknown error."))


def manual_selection(chatbot, result):

    specialties = result.get("specialties", [])

    if not specialties:
        print("\nNo specialties available.")
        return

    print("\nPlease choose a specialty manually:")

    for index, specialty in enumerate(specialties, start=1):
        print(f"{index}. {specialty}")

    while True:

        choice = input(
            "\nEnter specialty number (or 'cancel'): "
        ).strip().lower()

        if choice in ("cancel", "exit"):
            print("Manual selection cancelled.")
            return

        if not choice.isdigit():
            print("Invalid input. Please enter a number.")
            continue

        index = int(choice) - 1

        if not 0 <= index < len(specialties):
            print("Invalid number. Choose from the list.")
            continue

        specialty = specialties[index]

        print("\nSelected specialty:", specialty)

        hospital_result = chatbot.hospital_selector.search_by_specialty(
            specialty
        )

        display_hospitals(hospital_result)
        return


def display_result(result, chatbot):

    status = result.get("status")

    if status == "emergency":
        print("\n!!! EMERGENCY WARNING !!!")
        print(result.get("message"))
        print("\nPlease contact local emergency services immediately.")

    elif status == "question":
        print("\nVitaWay:", result["question"])

    elif status == "awaiting_confirmation":
        print("\nSuggested specialty:", result["specialty"])
        print("Do you agree? (yes/no)")

    elif status == "confirmed":
        print("\nSpecialty confirmed:", result["specialty"])

        hospital_result = result.get("hospital_result", {})
        display_hospitals(hospital_result)

    elif status == "manual_selection":
        print("\n" + result.get(
            "message",
            "Manual specialty selection is required."
        ))
        manual_selection(chatbot, result)

    elif status == "finished":
        print("\n", result.get("message", "Conversation finished."))

    elif status == "error":
        print("\nError:", result.get("message", "Something went wrong."))

    else:
        print("\nUnexpected response:", result)


def main():

    chatbot = VitaWayChatbot()

    print("=" * 45)
    print("             Welcome to VitaWay")
    print("       Healthcare Specialty Navigation")
    print("=" * 45)

    print("\nCommands:")
    print("- new  : Start a new conversation")
    print("- exit : Quit VitaWay")

    while True:

        message = input("\nYou: ").strip()

        if message.lower() in ["exit", "quit"]:
            print("\nThank you for using VitaWay!")
            break

        if message.lower() == "new":
            chatbot.reset()
            print("\nNew conversation started!")
            print("Please enter your new complaint.")
            continue

        if not message:
            print("Please enter a message.")
            continue

        result = chatbot.process_message(message)

        display_result(result, chatbot)

        if result.get("status") in [
            "confirmed",
            "emergency",
            "finished"
        ]:
            print("\nConversation completed.")
            print("Type 'new' to start again or 'exit' to quit.")


if __name__ == "__main__":
    main()
