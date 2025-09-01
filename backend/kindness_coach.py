from crewai_tools import MCPServerAdapter
from crewai import Agent, Task, Crew, LLM
from mcp import StdioServerParameters
import os
from datetime import datetime

# Disable CrewAI telemetry to avoid connection errors
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"

class KindnessCoachService:
    def __init__(self):
        # Simple server parameters - adjust the path as needed
        self.server_params = StdioServerParameters(
            command="python",
            args=["mcp_server/mcp_server.py"],  
            env=os.environ.copy(),
        )
        
        # Configure Ollama LLM
        self.llm = LLM(
            model="ollama/mistral:latest",
            base_url="http://localhost:11434"  
        )
        
    def run_kindness_session(self, user_mood=None, user_feeling=None):
        """Main method to run the Do Something Kind session"""
        print("🌟 Big Joy Project - Day 1: Do Something Kind")
        print("=" * 60)
        print("Today we'll find a small act of kindness that fits naturally into your day.")
        print("=" * 60)
        
        print(f"\n📡 Connecting to MCP server at: {self.server_params.args[0]}")
        
        try:
            with MCPServerAdapter(self.server_params) as mcp_tools:
                tools_list = list(mcp_tools)
                
                # Create the main kindness coach agent
                kindness_coach = Agent(
                    role='Kindness Coach',
                    goal=(
                        "Guide the user through a kindness planning session by having a natural conversation. "
                        "Start with intro, then STOP and wait for the user to describe their routine. "
                        "Only proceed after receiving user input about their daily life."
                    ),
                    backstory=(
                        "You are a warm, supportive coach who helps people discover small acts of kindness. "
                        "You know that the user is feeling stressed (mood 8/10) in the morning, so you'll suggest "
                        "quick, stress-free kindness acts that won't add pressure to their day."
                    ),
                    tools=tools_list,
                    verbose=True,
                    max_iter=15,
                    allow_delegation=False,
                    llm=self.llm,
                )
                
                # Include user's current state in the task description
                user_state = f"User mood: {user_mood}/10, feeling: {user_feeling}" if user_mood and user_feeling else ""
                
                # Create the conversation task
                conversation_task = Task(
                    description=f"""
                    Have a warm conversation to help the user plan a kindness act.
                    
                    Current state: {user_state}
                    
                    IMPORTANT INSTRUCTIONS:
                    1. First, use the 'intro' tool ONCE to greet the user
                    2. STOP and ask about their daily routine
                    3. WAIT for the user to respond with their routine
                    4. Only after they respond, use 'analyze_context' with their response
                    5. Use 'suggest_kindness_acts' with just the contexts list (no preferences object)
                    6. Present suggestions and ask which they prefer
                    7. Use 'create_kindness_plan' when they choose
                    8. End with 'outro'
                    
                    Key points:
                    - The user is stressed, so suggest quick acts (under 5 minutes)
                    - Be empathetic about their morning stress
                    - Never make up user responses
                    - Take breaks between tool calls to interact with the user
                    """,
                    expected_output=(
                        "A complete kindness plan that includes:\n"
                        "- A specific act of kindness the user chose\n"
                        "- When they'll do it today\n"
                        "- 3 simple steps to complete it\n"
                        "- What success looks like\n"
                        "- A backup plan if needed"
                    ),
                    agent=kindness_coach,
                    human_input=True
                )
                
                # Create and run the crew
                crew = Crew(
                    agents=[kindness_coach],
                    tasks=[conversation_task],
                    verbose=True,
                    process="sequential",
                    max_execution_time=None,
                    memory=False,
                )
                
                print("\n💝 Your Kindness Coach is ready to help you plan today's micro-act.")
                print("💡 Feel free to share any concerns - we'll find something that feels right for you.")
                print("=" * 60 + "\n")
                
                result = crew.kickoff()
                
                # Display the final kindness plan
                self._display_plan_summary(result)
                
                # Schedule reminder
                self._schedule_reminder()
                
        except Exception as e:
            print(f"\n❌ Error during session: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def _display_plan_summary(self, result):
        """Display a formatted summary of the kindness plan"""
        print("\n" + "=" * 60)
        print("✨ Your Kindness Plan for Today ✨")
        print("=" * 60)
        print(result)
        print("=" * 60)
        print("\n💝 Remember: Small acts create big ripples of joy!")
        print("📱 You'll receive a reminder 5 minutes before your scheduled time.")
        
    def _schedule_reminder(self):
        """Schedule a reminder for the kindness act"""
        print("\n⏰ When would you like to do your act of kindness?")
        print("1. Morning (9-11 AM)")
        print("2. Lunch time (12-1 PM)")
        print("3. Afternoon (2-4 PM)")
        print("4. Evening (5-7 PM)")
        print("5. Custom time")
        
        choice = input("\nYour choice (1-5) or enter a specific time: ").strip()
        
        # Check if user entered a specific time
        if any(indicator in choice.lower() for indicator in ['am', 'pm', ':']):
            selected_time = choice
        else:
            time_slots = {
                "1": "10:00 AM",
                "2": "12:30 PM", 
                "3": "3:00 PM",
                "4": "6:00 PM",
                "5": "custom"
            }
            
            if choice == "5" or choice not in time_slots:
                selected_time = input("Please enter your preferred time (e.g., 11:00 AM): ").strip()
            else:
                selected_time = time_slots.get(choice, "12:30 PM")
        
        print(f"\n✅ Great! I'll remind you at {selected_time}")
        print("💫 Looking forward to hearing how it goes!")

def check_in():
    """Morning check-in before the kindness act"""
    print("\n🌅 Good morning! Let's check in before today's kindness micro-act.")
    print("=" * 60)
    
    mood = input("How's your mood today? (0-10): ")
    feeling = input("In one sentence, how are you feeling? ")
    
    # Clean the mood input - remove quotes and whitespace
    mood_cleaned = mood.strip().strip("'\"")
    
    try:
        mood_value = int(mood_cleaned)
        if mood_value < 0 or mood_value > 10:
            print("⚠️ Mood should be between 0 and 10. Setting to 5.")
            mood_value = 5
    except ValueError:
        print("⚠️ Invalid mood value. Setting to 5.")
        mood_value = 5
    
    return {
        "mood": mood_value,
        "feeling": feeling.strip(),
        "timestamp": datetime.now().isoformat()
    }

def evening_reflection():
    """Evening reflection after the kindness act"""
    print("\n🌙 Evening Reflection")
    print("=" * 60)
    
    completed = input("Did you complete your kindness act today? (Y/N): ")
    
    if completed.strip().upper() == 'Y':
        moment = input("What was one standout moment from your act of kindness? ")
        uplift = input("Rate your mood uplift after the act (0-10): ")
        
        # Clean the uplift input
        uplift_cleaned = uplift.strip().strip("'\"")
        try:
            uplift_value = int(uplift_cleaned)
            if uplift_value < 0 or uplift_value > 10:
                uplift_value = 5
        except ValueError:
            uplift_value = 5
        
        print("\n✨ Wonderful! You've spread kindness today!")
        print("🎯 Tomorrow we'll explore 'Celebrate Another's Joy'")
        
        return {
            "completed": True,
            "standout_moment": moment.strip(),
            "mood_uplift": uplift_value
        }
    else:
        reason = input("No worries! What prevented you from doing it? ")
        print("\n💝 That's okay! Every day is a new opportunity.")
        print("🎯 We can try again tomorrow or move to the next micro-act.")
        
        return {
            "completed": False,
            "reason": reason.strip()
        }

def main():
    """Main entry point for the Do Something Kind micro-act"""
    print("\n" + "🌟" * 30)
    print("BIG JOY PROJECT - 7 Days of Micro-Acts")
    print("Day 2: Do Something Kind")
    print("🌟" * 30 + "\n")
    
    # Morning check-in
    check_in_data = check_in()
    print(f"\n[Logged mood: {check_in_data['mood']}/10, feeling: {check_in_data['feeling']}]")
    
    # Run the kindness coaching session
    coach = KindnessCoachService()
    coach.run_kindness_session(
        user_mood=check_in_data['mood'], 
        user_feeling=check_in_data['feeling']
    )
    
    # Evening reflection (in practice, this would be called later)
    print("\n[Later that day...]")
    reflection_data = evening_reflection()
    
    # Log the reflection data
    if reflection_data['completed']:
        print(f"\n[Logged: Completed with {reflection_data['mood_uplift']}/10 mood boost]")
    else:
        print(f"\n[Logged: Not completed - Reason: {reflection_data['reason']}]")
    
    print("\n🌟 See you tomorrow for Day 3: Celebrate Another's Joy! 🌟")

if __name__ == "__main__":
    main()