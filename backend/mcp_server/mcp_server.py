from mcp.server.fastmcp import FastMCP
from datetime import datetime
from typing import List, Optional
import json

# Create the MCP server instance
mcp = FastMCP("BigJoyKindnessServer")

# Export all tools
__all__ = ['mcp']

# Store user context and suggestions in memory
user_contexts = {}
kindness_suggestions = {
    "morning_routine": [
        "Make coffee for your roommate as well",
        "Leave a positive note on the bathroom mirror",
        "Send a good morning text to someone who might need it",
        "Play uplifting music while getting ready",
        "Smile at yourself in the mirror and say something kind"
    ],
    "commute": [
        "Give up your seat to someone who needs it more",
        "Compliment someone genuinely (their outfit, smile, etc.)",
        "Help someone with directions if they look lost",
        "Let someone merge in traffic with a smile",
        "Thank your bus driver or train conductor"
    ],
    "workplace": [
        "Bring an extra snack to share with a colleague",
        "Offer to help with a small task",
        "Write a thank-you note to someone who helped you",
        "Clean the common area without being asked",
        "Send an encouraging message to a stressed colleague"
    ],
    "home": [
        "Do a chore that's usually someone else's responsibility",
        "Cook a favorite meal for your family/roommates",
        "Call a relative just to check in",
        "Leave an encouraging note for someone",
        "Create a cozy space for someone to relax"
    ],
    "neighborhood": [
        "Help carry groceries for a neighbor",
        "Pick up litter in your area",
        "Compliment a neighbor's garden or pet",
        "Offer to water plants for someone away",
        "Leave a kind note on a neighbor's door"
    ]
}

@mcp.tool()
def intro() -> str:
    """Provides the introduction message for the kindness agent"""
    return (
        "Hello! I'm here to help you with the 'Do Something Kind' micro-act. "
        "This is all about finding small, meaningful ways to brighten someone's day. "
        "I'd love to learn about your daily routine so I can suggest kindness acts that fit naturally into your life. "
        "Could you tell me what a typical day looks like for you? For example, how do you start your morning, "
        "do you commute to work, what's your work environment like?"
    )

@mcp.tool()
def analyze_context(user_input: str) -> str:
    """Analyzes user input to identify contexts and opportunities for kindness"""
    contexts = []
    keywords = {
        "morning_routine": ["morning", "breakfast", "coffee", "wake up", "start my day", "alarm", "shower"],
        "commute": ["commute", "bus", "train", "drive", "traffic", "walk to work", "subway", "car"],
        "workplace": ["work", "office", "colleague", "coworker", "meeting", "desk", "thesis", "job", "boss"],
        "home": ["home", "family", "roommate", "apartment", "house", "evening", "dinner", "weekend"],
        "neighborhood": ["neighbor", "community", "building", "street", "local", "area", "block"]
    }
    
    user_input_lower = user_input.lower()
    for context, words in keywords.items():
        if any(word in user_input_lower for word in words):
            contexts.append(context)
    
    # Check for stress indicators
    stress_words = ["stress", "stressed", "overwhelming", "anxious", "worried", "thesis", "deadline", "pressure", "workload", "busy", "overloaded", "health"]
    is_stressed = any(word in user_input_lower for word in stress_words)
    
    # Check for sadness indicators
    sad_words = ["sad", "down", "depressed", "unhappy", "low", "blue", "miserable"]
    is_sad = any(word in user_input_lower for word in sad_words)
    
    # Build response string
    response_parts = []
    
    if contexts:
        response_parts.append(f"I identified these parts of your day where we can add kindness: {', '.join(contexts)}")
    else:
        response_parts.append("I notice you have a full day ahead")
    
    if is_stressed:
        response_parts.append("I also sense you're feeling stressed, so I'll suggest acts that are quick and won't add pressure")
    
    if is_sad:
        response_parts.append("I understand you're feeling down, so I'll focus on acts that might lift your spirits too")
    
    # Return analysis as a formatted string with JSON data
    analysis_data = {
        "contexts": contexts,
        "is_stressed": is_stressed,
        "is_sad": is_sad,
        "has_social_concerns": any(word in user_input_lower for word in ["shy", "nervous", "awkward", "anxious"]),
        "prefers_anonymous": any(word in user_input_lower for word in ["anonymous", "unnoticed", "secret"])
    }
    
    return f"{'. '.join(response_parts)}. [ANALYSIS_DATA:{json.dumps(analysis_data)}]"

@mcp.tool()
def suggest_kindness_acts(contexts: List[str]) -> str:
    """Suggests personalized kindness acts based on user's contexts"""
    
    prefs = {"is_stressed": True}
    
    # Additional stress-friendly suggestions
    stress_friendly_acts = {
        "workplace": [
            "Send a 'thinking of you' text to a friend during break",
            "Leave a kind sticky note for yourself tomorrow",
            "Share a funny meme with a coworker"
        ],
        "home": [
            "Text someone a photo that will make them smile",
            "Do one tiny thing to make your space nicer",
            "Send a voice note to someone you miss"
        ],
        "morning_routine": [
            "Write one thing you appreciate about yourself",
            "Send a good morning gif to a friend",
            "Leave a note for your future self"
        ]
    }
    
    # Process each context
    suggestion_text = "Based on your routine, here are some kindness acts that might work well:\n\n"
    
    for i, context in enumerate(contexts[:3], 1):  
        # Get appropriate suggestions based on emotional state
        if prefs.get("is_stressed"):
            context_suggestions = stress_friendly_acts.get(context, kindness_suggestions.get(context, []))[:2]
        else:
            context_suggestions = kindness_suggestions.get(context, [])[:2]
        
        if context_suggestions:
            context_name = context.replace("_", " ").title()
            suggestion_text += f"**During your {context_name}:**\n"
            for suggestion in context_suggestions:
                suggestion_text += f"  • {suggestion} (takes 3-5 minutes)\n"
            suggestion_text += "\n"
    
    if not contexts:
        # Provide generic suggestions
        suggestion_text += "Here are some simple acts you can do anytime:\n"
        suggestion_text += "  • Send an appreciative text to someone\n"
        suggestion_text += "  • Hold the door for someone\n"
        suggestion_text += "  • Leave a positive online review\n"
    
    return suggestion_text

@mcp.tool()
def create_kindness_plan(chosen_act: str, timing: str, modifications: Optional[str] = None) -> str:
    """Creates a detailed plan for the chosen kindness act"""
    plan_text = "## Your Kindness Plan\n\n"
    plan_text += f"**What:** {chosen_act}\n"
    plan_text += f"**When:** {timing}\n\n"
    
    # Add specific steps based on the act
    plan_text += "**Steps:**\n"
    
    if "coffee" in chosen_act.lower():
        plan_text += "1. Ask your roommate how they like their coffee\n"
        plan_text += "2. Prepare both cups at the same time\n"
        plan_text += "3. Deliver with a smile and 'Have a great day!'\n\n"
        plan_text += "**Success criteria:** You made someone's morning a little brighter\n"
        plan_text += "**Fallback:** If they're not home, leave a kind note instead"
    
    elif "text" in chosen_act.lower() or "message" in chosen_act.lower():
        plan_text += "1. Think of someone who might appreciate hearing from you\n"
        plan_text += "2. Write a genuine message (even just 'thinking of you!')\n"
        plan_text += "3. Hit send and feel the connection\n\n"
        plan_text += "**Success criteria:** You reached out with kindness\n"
        plan_text += "**Fallback:** If you can't think of what to say, send a funny gif or emoji"
    
    elif "note" in chosen_act.lower():
        plan_text += "1. Find a small piece of paper or sticky note\n"
        plan_text += "2. Write something encouraging (e.g., 'You're doing great!')\n"
        plan_text += "3. Place it where they'll find it\n\n"
        plan_text += "**Success criteria:** You left an encouraging message\n"
        plan_text += "**Fallback:** Send an encouraging text if notes aren't feasible"
    
    elif "compliment" in chosen_act.lower():
        plan_text += "1. Notice something genuine you appreciate\n"
        plan_text += "2. Make eye contact and smile\n"
        plan_text += "3. Share your compliment clearly and warmly\n\n"
        plan_text += "**Success criteria:** You shared genuine appreciation\n"
        plan_text += "**Fallback:** Write it on a note if speaking feels too hard"
    
    else:
        # Generic steps
        plan_text += "1. Take a moment to prepare mentally\n"
        plan_text += f"2. {chosen_act}\n"
        plan_text += "3. Notice how it feels to spread kindness\n\n"
        plan_text += "**Success criteria:** You completed an act of kindness\n"
        plan_text += "**Fallback:** Choose a simpler version if needed"
    
    if modifications:
        plan_text += f"\n**Your modifications:** {modifications}"
    
    return plan_text

@mcp.tool()
def address_concern(concern: str) -> str:
    """Provides advice for common concerns about performing acts of kindness"""
    concern_lower = concern.lower()
    
    if any(word in concern_lower for word in ["stress", "health", "workload", "overwhelmed", "too much", "busy"]):
        return (
            "I completely understand - when you're stressed about health and workload, adding anything else feels overwhelming. "
            "Here's how we can make this work:\n\n"
            "• Choose acts that take less than 2 minutes\n"
            "• Pick something you're already doing (like making coffee) and just extend it slightly\n"
            "• Consider acts that might actually help you de-stress (like sending a funny text)\n"
            "• Remember: being kind to yourself counts too - maybe your act is taking a proper break\n\n"
            "The goal isn't to add stress, but to find a tiny moment of connection that might actually lighten your day."
        )
    
    elif any(word in concern_lower for word in ["shy", "nervous", "anxious", "awkward"]):
        return (
            "Feeling nervous about social interactions is completely normal! Let's work with that:\n\n"
            "• Start with anonymous acts (leaving notes, cleaning shared spaces)\n"
            "• Try digital kindness (texts, emails) which gives you time to think\n"
            "• Practice with people you're comfortable with first\n"
            "• Remember: most people are touched by kindness, even if they seem surprised\n\n"
            "We can find acts that feel authentic to your personality."
        )
    
    elif any(word in concern_lower for word in ["time", "no time", "rushed"]):
        return (
            "Time is precious, I get it. The good news is:\n\n"
            "• Many acts take literally 30 seconds (holding a door, smiling)\n"
            "• You can piggyback on existing activities\n"
            "• Even thinking kind thoughts about someone counts\n"
            "• A 2-minute act can improve your whole day\n\n"
            "What if we found something that fits seamlessly into what you're already doing?"
        )
    
    else:
        return (
            f"I hear your concern about: {concern}\n\n"
            "Let's think about this together:\n"
            "• What specifically worries you?\n"
            "• How can we modify the act to feel more comfortable?\n"
            "• Would a different act feel better?\n\n"
            "Remember, the best kindness act is one that feels right for you. There's no wrong way to be kind!"
        )

@mcp.tool()
def outro() -> str:
    """Provides the closing message for the kindness agent"""
    return (
        "You've taken a wonderful step by planning this act of kindness! "
        "Remember, even the smallest gesture can create ripples of positivity. "
        "Your willingness to brighten someone's day, despite your own stress, shows real strength. "
        "I believe in you, and I'm excited to hear how it goes! 💝\n\n"
        "See you tomorrow for another micro-act of joy!"
    )

@mcp.tool()
def get_alternative_acts(original_act: str, reason_for_change: str) -> str:
    """Provides alternative kindness acts based on why the original didn't work"""
    alternatives_text = f"No problem! Since {reason_for_change}, here are some alternatives:\n\n"
    
    if any(word in reason_for_change.lower() for word in ["social", "shy", "nervous", "people"]):
        alternatives_text += "**Less social options:**\n"
        alternatives_text += "• Leave an anonymous positive note somewhere\n"
        alternatives_text += "• Do a secret good deed (clean a shared space)\n"
        alternatives_text += "• Send an appreciative email or text\n"
        alternatives_text += "• Donate online to a cause you care about\n"
    
    elif any(word in reason_for_change.lower() for word in ["time", "busy", "rushed"]):
        alternatives_text += "**Super quick options (under 1 minute):**\n"
        alternatives_text += "• Hold the door for someone\n"
        alternatives_text += "• Let someone go first in line\n"
        alternatives_text += "• Send a heart emoji to someone\n"
        alternatives_text += "• Smile genuinely at someone\n"
    
    elif any(word in reason_for_change.lower() for word in ["opportunity", "alone", "remote"]):
        alternatives_text += "**Acts you can do from anywhere:**\n"
        alternatives_text += "• Write a positive online review for a small business\n"
        alternatives_text += "• Send an encouraging message to someone\n"
        alternatives_text += "• Share someone's work on social media\n"
        alternatives_text += "• Call someone who might be lonely\n"
    
    else:
        alternatives_text += "**Simple universal options:**\n"
        alternatives_text += "• Practice self-kindness (counts too!)\n"
        alternatives_text += "• Send a gratitude text\n"
        alternatives_text += "• Share something that made you smile\n"
        alternatives_text += "• Write down kind thoughts about someone\n"
    
    alternatives_text += "\nWhich of these feels more doable for you?"
    
    return alternatives_text

@mcp.tool()
def log_kindness_act(user_id: str, act: str, completed: bool, reflection: Optional[str] = None) -> str:
    """Logs the completion of a kindness act"""
    # Log the data (in production, this would save to a database)
    timestamp = datetime.now().isoformat()
    print(f"[LOG] Kindness act - User: {user_id}, Act: {act}, Completed: {completed}, Time: {timestamp}")
    
    if completed:
        return f"✨ Wonderful! You've completed: '{act}'\n\nThis small action created a ripple of positivity. {reflection if reflection else ''}"
    else:
        return f"No worries at all! Tomorrow brings new opportunities for kindness.\n\nWhat prevented you: {reflection if reflection else 'No reason specified'}"

if __name__ == "__main__":
    import sys
    print("🚀 MCP Server starting on stdio transport...", file=sys.stderr)
    try:
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        print("\n👋 MCP Server stopped.", file=sys.stderr)
    except Exception as e:
        print(f"❌ MCP Server error: {e}", file=sys.stderr)
        sys.exit(1)