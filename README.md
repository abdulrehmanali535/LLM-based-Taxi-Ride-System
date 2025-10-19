This project implements a Multi-Agent Ride-Sharing System using:

Flask (Backend) — APIs, WebSocket communication, and agent orchestration.
React (Frontend) — real-time passenger/driver dashboards with chat integration.
LLM Agents — simulate intelligent billing, dispatching, and coordination between driver/passenger.

Agents communicate automatically to:

Estimate distances and fares using AI.
Match drivers based on rates and proximity.
Manage live chat during confirmed rides.
Handle multi-step state transitions via WebSockets.

Agent Overview:
Agent Name Role Description
BillingAgent Calculates fare Uses LLM to estimate city-to-city distance and compute total fare with commission
DriverAgent Manages drivers Tracks availability and location of all drivers
PassengerAgent Manages passengers Handles ride requests and updates
DispatchAgent Smart dispatcher Chooses the most suitable driver
CoordinatorAgent Workflow orchestrator Bridges communication between all other agents

WebSocket Features:

Live updates for ride requests.
Real-time driver acceptance/rejection.
Passenger–Driver chat via Socket.IO.

Testing (Automated) with pytest:

Billing distance & fallback
Driver availability toggle
Dispatch agent logic
Passenger request flow
Chat system mock integration

To run tests:

pytest tests/test_system_full.py -v

To run frontend:

cd frontend
npm install
npm run dev

To run backend:

We have to run 4 agents in indiviual terminal (To Check Each is Working or not):

cd backend/agents
cd passenger_agent
python app.py

cd backend/agents
cd billing_agent
python app.py

cd backend/agents
cd dispatch_agent
python app.py

cd backend/agents
cd driver_agent
python app.py

To run DB Server:

cd backend
python run_server.py

To run Main app Gateway:

cd backend/gateway
python app.py
