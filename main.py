"""
Interactive CLI for the AutoStream AI Agent.

Runs a multi-turn conversational loop with state persistence across turns
via LangGraph MemorySaver. Uses colorama for colored terminal output.
"""

import os
import sys
from uuid import uuid4

from dotenv import load_dotenv

load_dotenv()
from colorama import Fore, Style, init
from langchain_core.messages import HumanMessage

from agent.graph import app, create_initial_state


# Initialize colorama for cross-platform colored output
init(autoreset=True)





def print_banner():
    """Print welcome banner."""
    banner = f"""
{Fore.GREEN}╔════════════════════════════════════════════════════╗
║                                                    ║
║            Welcome to AutoStream AI!        ║
║     Automated video editing for creators           ║
║                                                    ║
║          Type "/quit" to exit anytime              ║
╚════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)


def format_user_message(text: str) -> str:
    """Format user message with color."""
    return f"{Fore.CYAN}You: {text}{Style.RESET_ALL}"


def format_agent_message(text: str) -> str:
    """Format agent message with color."""
    return f"{Fore.GREEN}AutoStream: {text}{Style.RESET_ALL}"


def format_system_message(text: str) -> str:
    """Format system message with color."""
    return f"{Fore.YELLOW}{text}{Style.RESET_ALL}"


def run_chat_loop():
    """
    Run the interactive chat loop with state persistence.
    
    Maintains a unique thread_id per session for MemorySaver to track state.
    Breaks when lead_captured is True or user types "/quit".
    """
    print_banner()
    
    # Generate unique thread ID for this session
    thread_id = str(uuid4())
    print(format_system_message(f"Session ID: {thread_id}\n"))
    
    # Initialize agent state
    state = create_initial_state()
    
    while True:
        try:
            # Read user input
            user_input = input(f"{Fore.CYAN}You: {Style.RESET_ALL}").strip()
            
            # Handle exit command
            if user_input.lower() == "/quit":
                print(format_system_message("Goodbye! Thank you for chatting with AutoStream."))
                break
            
            # Skip empty input
            if not user_input:
                continue
            
            # Append user message to state
            state["messages"].append(HumanMessage(content=user_input))
            
            # Invoke the agent graph with thread_id for state persistence
            config = {"configurable": {"thread_id": thread_id}}
            result = app.invoke(state, config=config)
            
            # Extract and print the last agent response
            if result["messages"]:
                last_message = result["messages"][-1]
                agent_response = getattr(last_message, "content", "")
                print(format_agent_message(agent_response))
            
            # Update state for next iteration
            state = result
            
            # Check if lead was captured (success condition)
            if result.get("lead_captured"):
                print(format_system_message("\n✅ Lead successfully captured! Ending session."))
                break
                
        except KeyboardInterrupt:
            print(format_system_message("\n\nSession interrupted. Goodbye!"))
            break
        except Exception as e:
            print(format_system_message(f"Error: {str(e)}"))
            print(format_system_message("Please try again or type /quit to exit.\n"))


def main():
    """
    Main entry point.
    
    Raises:
        EnvironmentError: If GOOGLE_API_KEY not set.
    """
    if not os.getenv("OPENAI_API_KEY"):
        print(format_system_message(
            "Error: OPENAI_API_KEY not set.\n"
            "Please create a .env file with: OPENAI_API_KEY=your_openai_api_key_here"
        ))
        sys.exit(1)
    
    run_chat_loop()


if __name__ == "__main__":
    main()
