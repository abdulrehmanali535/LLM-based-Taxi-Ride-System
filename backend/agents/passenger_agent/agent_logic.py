from common.llm_agent_factory import create_autogen_agent
passenger_brain = create_autogen_agent(
    name="PassengerAgent",
    system_prompt=(
        "You are a helpful passenger assistant. Confirm and summarize ride details clearly."
    )
)
def summarize_request(ride):
    #Generate a human-readable summary of the ride confirmation
    try:
        summary = passenger_brain.generate_reply(
            f"Summarize this ride confirmation in 1-2 sentences for the user: {ride}"
        )
        return summary or "Your ride is confirmed."
    except Exception as e:
        print("PassengerAgent AutoGen error:", e)
        return "Your ride is confirmed."