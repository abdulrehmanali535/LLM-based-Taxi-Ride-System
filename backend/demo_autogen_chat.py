from common.llm_agent_factory import create_autogen_agent
# Create Gemini-powered AutoGen agents
passenger = create_autogen_agent(
    "PassengerAgent",
    "You are a passenger requesting taxi rides. Respond clearly with details like pickup and dropoff."
)
dispatch = create_autogen_agent(
    "DispatchAgent",
    "You are a ride dispatcher who assigns available drivers based on ride requests."
)
# Start AutoGen conversation
print("\n Starting AutoGen conversation between agents...\n")
user_message = "Hi, I need a ride from Lahore to Rawalpindi."
p_msg = passenger.generate_reply(user_message)
print(f" PassengerAgent: {p_msg}")
d_msg = dispatch.generate_reply(f"Passenger says: {p_msg}")
print(f" DispatchAgent: {d_msg}")
# conversation for a few rounds
for i in range(2):
    p_msg = passenger.generate_reply(f"Dispatch replied: {d_msg}")
    print(f" PassengerAgent: {p_msg}")
    d_msg = dispatch.generate_reply(f"Passenger replied: {p_msg}")
    print(f" DispatchAgent: {d_msg}")
print("\n AutoGen demo completed successfully!")
