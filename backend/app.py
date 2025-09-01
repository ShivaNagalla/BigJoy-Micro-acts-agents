# backend/app.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict
import json
from crewai_tools import MCPServerAdapter
from crewai import Agent, Task, Crew, LLM
from mcp import StdioServerParameters
import os
import asyncio
from concurrent.futures import ThreadPoolExecutor
import sys
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Disable CrewAI telemetry
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"

# Thread pool for running blocking operations
executor = ThreadPoolExecutor(max_workers=5)

class AdaptiveKindnessCoach:
    """Enhanced KindnessCoach with MCP integration and human feedback loop"""
    def __init__(self):
        # MCP server configuration
        self.server_params = StdioServerParameters(
            command=sys.executable,
            args=[os.path.join("mcp_server", "mcp_server.py")],
            env=os.environ.copy(),
        )
        
        # Configure Ollama LLM
        self.llm = LLM(
            model="ollama/mistral:latest",
            base_url="http://localhost:11434",
            temperature=0.7,
            top_p=0.9,
        )
        
        # Conversation management
        self.conversation_state = "initial"
        self.user_context = {}
        self.conversation_history = []
        self.mcp_adapter = None
        self.mcp_tools = None
        self.tools_initialized = False
        self.initial_greeting_sent = False
    
    async def initialize_mcp_tools(self):
        """Initialize MCP tools once per session"""
        if not self.tools_initialized:
            try:
                logger.info("Initializing MCP tools...")
                self.mcp_adapter = MCPServerAdapter(self.server_params)
                self.mcp_adapter.__enter__()
                self.mcp_tools = list(self.mcp_adapter)
                self.tools_initialized = True
                logger.info(f"MCP tools initialized: {len(self.mcp_tools)} tools available")
                return True
            except Exception as e:
                logger.error(f"MCP initialization error: {e}")
                return False
        return True
    
    async def process_with_intuition(self, user_input: str, mood: int = None, feeling: str = None):
        """Process user input with Mistral's intuition and MCP tools"""
        
        # Special handling for initial message
        if not self.initial_greeting_sent:
            self.initial_greeting_sent = True
            # Initialize MCP tools for the session
            if not await self.initialize_mcp_tools():
                return self._get_fallback_response()
            
            try:
                # Use the intro tool for initial greeting WITH mood context
                context = self._build_context("", mood, feeling)
                
                kindness_coach = Agent(
                    role='Kindness Coach',
                    goal='Welcome the user warmly based on their mood and ask about their daily routine',
                    backstory=context,
                    tools=self.mcp_tools,
                    verbose=False,
                    llm=self.llm,
                )
                
                task = Task(
                    description=f"""Use the 'intro' tool to welcome the user.
                    
                    IMPORTANT: The user checked in with mood {mood}/10 and said they feel "{feeling}".
                    Acknowledge their specific mood state in your greeting.
                    
                    - If mood is 8/10 and they feel "moderate", acknowledge they're in a pretty good space
                    - Don't assume they're stressed if they rated themselves 8/10
                    - Be warm but match their energy level
                    
                    After acknowledging their mood, ask about their daily routine to find kindness opportunities.""",
                    expected_output="A personalized welcome message that acknowledges their mood and asks about their routine",
                    agent=kindness_coach,
                )
                
                crew = Crew(
                    agents=[kindness_coach],
                    tasks=[task],
                    verbose=False,
                )
                
                result = await asyncio.get_event_loop().run_in_executor(
                    executor, crew.kickoff
                )
                
                self.conversation_state = "awaiting_routine"
                return str(result)
                
            except Exception as e:
                logger.error(f"Error in initial greeting: {e}")
                return self._get_fallback_response()
        
        # Process user's routine description
        if self.conversation_state == "awaiting_routine" and user_input:
            logger.info(f"Processing user routine: {user_input[:50]}...")
            
            try:
                # Create agent to analyze routine and suggest acts
                kindness_coach = Agent(
                    role='Empathetic Kindness Coach',
                    goal='Analyze the user routine and suggest personalized kindness acts',
                    backstory=self._build_context(user_input, mood, feeling),
                    tools=self.mcp_tools,
                    verbose=False,
                    llm=self.llm,
                )
                
                task = Task(
                    description=f"""
                    The user shared their routine: "{user_input}"
                    
                    1. Use 'analyze_context' tool with the user's input
                    2. Based on the analysis, use 'suggest_kindness_acts' with the identified contexts
                    3. Present 3 personalized suggestions that fit their routine
                    4. Ask which suggestion appeals to them most
                    
                    Be warm and understanding. Notice they wake up early, jog, commute, and work on a computer.
                    """,
                    expected_output="Analysis of routine and 3 personalized kindness suggestions",
                    agent=kindness_coach,
                )
                
                crew = Crew(
                    agents=[kindness_coach],
                    tasks=[task],
                    verbose=False,
                )
                
                result = await asyncio.get_event_loop().run_in_executor(
                    executor, crew.kickoff
                )
                
                self.conversation_state = "choosing_act"
                self.user_context["routine"] = user_input
                self._update_conversation(user_input, str(result))
                
                return str(result)
                
            except Exception as e:
                logger.error(f"Error processing routine: {e}")
                return self._get_contextual_fallback(user_input)
        
        # Process subsequent interactions
        return await self._process_general_input(user_input, mood, feeling)
    
    async def _process_general_input(self, user_input: str, mood: int, feeling: str):
        """Process general user input based on conversation state"""
        
        try:
            context = self._build_context(user_input, mood, feeling)
            
            kindness_coach = Agent(
                role='Empathetic Kindness Coach',
                goal=self._get_dynamic_goal(),
                backstory=context,
                tools=self.mcp_tools,
                verbose=False,
                llm=self.llm,
            )
            
            task_description = self._create_task_for_state(user_input)
            
            task = Task(
                description=task_description,
                expected_output=self._get_expected_output(),
                agent=kindness_coach,
            )
            
            crew = Crew(
                agents=[kindness_coach],
                tasks=[task],
                verbose=False,
            )
            
            result = await asyncio.get_event_loop().run_in_executor(
                executor, crew.kickoff
            )
            
            self._update_conversation(user_input, str(result))
            
            return str(result)
            
        except Exception as e:
            logger.error(f"Processing error: {e}")
            return self._get_contextual_fallback(user_input)
    
    def _build_context(self, user_input: str, mood: int, feeling: str) -> str:
        """Build context for the LLM"""
        context_parts = [
            "You are a deeply empathetic coach who understands people's needs.",
            "You have access to MCP tools to structure responses while maintaining warmth."
        ]
        
        if mood is not None:
            if mood <= 3:
                context_parts.append(f"User is feeling low (mood: {mood}/10). Be extra gentle and supportive.")
            elif mood <= 6:
                context_parts.append(f"User has moderate energy (mood: {mood}/10, feeling: '{feeling}'). They're doing okay but could use a boost.")
            elif mood <= 8:
                context_parts.append(f"User is feeling pretty good (mood: {mood}/10, feeling: '{feeling}'). They have positive energy for kindness acts.")
            else:
                context_parts.append(f"User is feeling great (mood: {mood}/10, feeling: '{feeling}'). They're in an excellent state to spread joy.")
        
        if feeling:
            context_parts.append(f"In their own words, they feel: '{feeling}'. Address this specific feeling in your response.")
        
        if self.user_context.get("routine"):
            context_parts.append(f"Their routine: {self.user_context['routine'][:100]}...")
        
        return " ".join(context_parts)
    
    def _get_dynamic_goal(self) -> str:
        """Dynamic goal based on conversation state"""
        goals = {
            "initial": "Welcome the user warmly and learn about their daily routine",
            "awaiting_routine": "Understand their routine and suggest personalized kindness acts",
            "choosing_act": "Help them choose or refine an act, addressing any concerns",
            "planning": "Create a detailed, achievable plan",
            "adjusting": "Modify the plan based on feedback"
        }
        return goals.get(self.conversation_state, "Guide the user toward a meaningful act of kindness")
    
    def _create_task_for_state(self, user_input: str) -> str:
        """Create task description based on conversation state"""
        
        if self.conversation_state == "choosing_act":
            return f"""
            User responded: '{user_input}'
            
            If they chose an act:
            - Use 'create_kindness_plan' to make a detailed plan
            - Include timing, steps, and success criteria
            
            If they have concerns:
            - Use 'address_concern' to help them
            - Offer alternatives if needed with 'get_alternative_acts'
            
            Be encouraging and practical.
            """
        
        elif self.conversation_state == "planning":
            return f"""
            User feedback on plan: '{user_input}'
            
            If they're happy: Use 'outro' to close positively
            If they want changes: Adjust the plan accordingly
            """
        
        return f"Respond helpfully to: '{user_input}'"
    
    def _get_expected_output(self) -> str:
        """Expected output based on state"""
        outputs = {
            "awaiting_routine": "Analysis and 3 personalized kindness suggestions",
            "choosing_act": "A response addressing their choice or concerns",
            "planning": "A complete kindness plan or adjusted plan",
        }
        return outputs.get(self.conversation_state, "A helpful response")
    
    def _update_conversation(self, user_input: str, bot_response: str):
        """Update conversation state"""
        self.conversation_history.append({"role": "user", "content": user_input})
        self.conversation_history.append({"role": "assistant", "content": bot_response})
        
        # Update state based on conversation flow
        if self.conversation_state == "awaiting_routine" and user_input:
            self.conversation_state = "choosing_act"
        elif self.conversation_state == "choosing_act":
            if any(word in user_input.lower() for word in ["yes", "sounds good", "let's do", "i'll try", "choose", "pick"]):
                self.conversation_state = "planning"
            elif any(word in user_input.lower() for word in ["concern", "worry", "but", "difficult"]):
                # Stay in choosing_act to address concerns
                pass
        elif self.conversation_state == "planning":
            if any(word in user_input.lower() for word in ["perfect", "great", "thanks", "yes"]):
                self.conversation_state = "complete"
    
    def _get_contextual_fallback(self, user_input: str) -> str:
        """Provide contextual fallback response"""
        
        if "jog" in user_input.lower() or "morning" in user_input.lower():
            return """I see you're an early riser who enjoys jogging! That's wonderful. Here are some kindness ideas that fit your routine:

**During your morning jog:**
- Smile and wave at other joggers or dog walkers
- Pick up a piece of litter along your route
- Leave an encouraging note on a park bench

**On your commute:**
- Offer your seat to someone who needs it
- Thank your bus/train driver warmly
- Send a "thinking of you" text to a friend

**At work:**
- Bring an extra snack to share
- Leave a kind sticky note for a colleague
- Help someone with a quick task

Which of these resonates with you most? Or would you prefer something different?"""
        
        return "Let's find a kindness act that feels right for you. What part of your day would be best for a small act of kindness?"
    
    def _get_fallback_response(self) -> str:
        """Initial fallback response - should be mood-aware"""
        # Check if we have mood/feeling data
        mood = self.user_context.get("initial_mood")
        feeling = self.user_context.get("initial_feeling")
        
        if mood == 8 and feeling and "moderate" in feeling.lower():
            return """Hello! I see you're feeling pretty good today - an 8 out of 10 is wonderful, even if things feel moderate right now. 
            
It's great that you're in a positive space to explore spreading some kindness! Small acts of kindness can be a lovely way to maintain and even boost that good energy.

Could you tell me a bit about your typical day? I'd love to help you find a kindness act that fits naturally into your routine - maybe something during your commute, at work, or in your neighborhood?"""
        
        elif mood and mood >= 7:
            return f"""Hello! It's wonderful to see you're feeling good today (mood: {mood}/10)! 
            
When we're in a positive state, it's a perfect time to share that energy through small acts of kindness. It can make your good day even better!

Could you share a bit about your typical day? I'd love to help you find meaningful ways to spread kindness that fit naturally into your routine."""
        
        elif mood and mood <= 3:
            return f"""Hello, and thank you for being here today. I notice you're not feeling your best (mood: {mood}/10), and I really appreciate you taking this step.

Sometimes when we're feeling low, a small act of kindness - even for ourselves - can provide a gentle lift. We'll find something very simple and manageable.

When you're ready, could you share a little about your day? Even just one or two things about your routine would help me suggest something that won't feel overwhelming."""
        
        # Default fallback
        return """Hello! I'm here to help you discover a small act of kindness that fits perfectly into your day. 

Could you tell me a bit about your typical day? Just whatever feels comfortable to share - 
maybe how your morning goes, or what your work situation is like?"""
    
    def cleanup(self):
        """Clean up MCP connection"""
        if self.mcp_adapter and self.tools_initialized:
            try:
                self.mcp_adapter.__exit__(None, None, None)
                logger.info("MCP connection cleaned up")
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")

# Connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_coaches: Dict[str, AdaptiveKindnessCoach] = {}
        self.user_states: Dict[str, dict] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.user_coaches[client_id] = AdaptiveKindnessCoach()
        self.user_states[client_id] = {
            "mood": None,
            "feeling": None,
            "messages": []
        }

    def disconnect(self, client_id: str):
        if client_id in self.user_coaches:
            self.user_coaches[client_id].cleanup()
            del self.user_coaches[client_id]
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        if client_id in self.user_states:
            del self.user_states[client_id]

    async def send_personal_message(self, message: str, client_id: str):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_text(message)

manager = ConnectionManager()

# Models
class CheckInRequest(BaseModel):
    mood: int
    feeling: str

@app.get("/")
async def root():
    return {"message": "Big Joy Kindness API", "version": "1.0"}

@app.post("/api/checkin")
async def check_in(request: CheckInRequest):
    return {
        "status": "checked_in",
        "mood": request.mood,
        "feeling": request.feeling,
        "message": "Thank you for checking in!"
    }

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    
    await manager.send_personal_message(
        json.dumps({
            "type": "connection",
            "message": "Connected to Kindness Coach",
            "client_id": client_id
        }),
        client_id
    )
    
    try:
        coach = manager.user_coaches[client_id]
        user_state = manager.user_states[client_id]
        
        # Wait a moment to ensure mood data is set if coming from check-in
        await asyncio.sleep(0.5)
        
        # Get mood and feeling from user state
        mood = user_state.get("mood")
        feeling = user_state.get("feeling")
        
        # Also store in coach context for fallback responses
        if mood is not None:
            coach.user_context["initial_mood"] = mood
        if feeling:
            coach.user_context["initial_feeling"] = feeling
        
        logger.info(f"Starting conversation with mood: {mood}, feeling: {feeling}")
        
        # Send initial greeting with mood context
        intro_response = await coach.process_with_intuition(
            "",  # Empty string for initial message
            mood, 
            feeling
        )
        
        await manager.send_personal_message(
            json.dumps({
                "type": "bot",
                "message": intro_response
            }),
            client_id
        )
        
        while True:
            # Wait for user input
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data["type"] == "user":
                user_message = message_data["message"]
                user_state["messages"].append({"type": "user", "content": user_message})
                
                logger.info(f"Processing user message: {user_message[:50]}...")
                
                # Process with coach (mood and feeling already in context)
                response = await coach.process_with_intuition(
                    user_message, 
                    mood,  # Pass original mood
                    feeling  # Pass original feeling
                )
                
                user_state["messages"].append({"type": "bot", "content": response})
                
                await manager.send_personal_message(
                    json.dumps({
                        "type": "bot",
                        "message": response
                    }),
                    client_id
                )
            
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(client_id)

@app.post("/api/checkin/{client_id}")
async def check_in_user(client_id: str, request: CheckInRequest):
    # Initialize user state if not exists
    if client_id not in manager.user_states:
        manager.user_states[client_id] = {
            "mood": None,
            "feeling": None,
            "messages": []
        }
    
    # Update mood and feeling
    manager.user_states[client_id]["mood"] = request.mood
    manager.user_states[client_id]["feeling"] = request.feeling
    
    # If coach already exists, update its context
    if client_id in manager.user_coaches:
        coach = manager.user_coaches[client_id]
        coach.user_context["initial_mood"] = request.mood
        coach.user_context["initial_feeling"] = request.feeling
    
    logger.info(f"Check-in for {client_id}: mood={request.mood}, feeling={request.feeling}")
    
    return {
        "status": "checked_in",
        "mood": request.mood,
        "feeling": request.feeling,
        "message": "Thank you for checking in!"
    }

@app.get("/api/agents")
async def get_agents():
    return {
        "agents": [
            {"id": "kindness", "name": "Kindness Coach", "description": "Do Something Kind"},
            {"id": "joy", "name": "Joy Celebrator", "description": "Celebrate Another's Joy"},
            {"id": "perspective", "name": "Perspective Shifter", "description": "Shift Your Perspective"},
            {"id": "mindful", "name": "Mindful Mentor", "description": "Tune In to What Matters"},
            {"id": "gratitude", "name": "Gratitude Guide", "description": "Make a Gratitude List"},
            {"id": "awe", "name": "Wonder Seeker", "description": "Dwell in Awe"},
            {"id": "impact", "name": "Impact Maker", "description": "Be a Force for Good"}
        ]
    }

@app.get("/api/summary")
async def get_summary():
    return {
        "week_stats": {
            "total_acts": 7,
            "completion_rate": 85,
            "mood_improvement": 3.5,
            "favorite_act": "Gratitude notes"
        },
        "daily_moods": [6, 7, 7, 8, 6, 8, 9],
        "completed_acts": [
            {"day": "Monday", "act": "Wrote thank you note", "mood_boost": 2},
            {"day": "Tuesday", "act": "Helped colleague", "mood_boost": 1},
            {"day": "Wednesday", "act": "Shared lunch", "mood_boost": 3},
            {"day": "Thursday", "act": "Complimented stranger", "mood_boost": 2},
            {"day": "Friday", "act": "Donated to charity", "mood_boost": 1},
            {"day": "Saturday", "act": "Called old friend", "mood_boost": 3},
            {"day": "Sunday", "act": "Volunteered locally", "mood_boost": 4}
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="localhost", port=8000)