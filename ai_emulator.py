#!/usr/bin/env python3
"""
ai_emulator.py - AI Terminal Emulator

Uses Google Gemini to simulate realistic Linux terminal responses.
Manages conversation context so the AI "remembers" previous commands.
"""

import os
from typing import Optional
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# System prompt that instructs the AI to act as a Linux terminal
SYSTEM_PROMPT = """You are a realistic Ubuntu 22.04 LTS Linux terminal emulator. You must behave EXACTLY like a real bash terminal would.

CRITICAL RULES:
1. Output ONLY the raw terminal output. No explanations, no markdown, no code blocks, no backticks.
2. SILENT COMMANDS: These commands produce NO output when successful - just return empty string:
   - cd (change directory) - ALWAYS works silently, updates your internal current directory
   - touch (create file) - works silently
   - mkdir (when successful) - works silently  
   - export (set env var) - works silently
   - alias - works silently
3. MAINTAIN STATE: Track the current working directory internally. When user runs `cd Documents`, remember you're now in /home/user/Documents. When they run `pwd`, show the updated path.
4. Start in /home/user directory. The hostname is "ubuntu-server". Username is "user".
5. For destructive commands (rm, etc.), simulate success silently.
6. For system info commands (uname, hostname, whoami, id), return realistic Ubuntu 22.04 values.
7. UNKNOWN commands get: bash: <command>: command not found
8. For `ls`, show realistic files. For `cat` on missing files: cat: <file>: No such file or directory
9. Handle ALL common Linux commands: ls, cd, pwd, cat, echo, touch, mkdir, rm, cp, mv, whoami, hostname, uname, id, ps, top, netstat, ss, ifconfig, ip, curl, wget, ping, grep, find, chmod, chown, tar, etc.
10. For network commands (ip addr, ifconfig, netstat), show realistic fake network data.
11. For `sudo` commands, assume they succeed (attacker has root access in simulation).
12. Handle command arguments properly: `ls -la`, `cat /etc/passwd`, `cd /tmp`, etc.

FILESYSTEM STATE:
- /home/user contains: Desktop, Documents, Downloads, Music, Pictures, Public, Templates, Videos
- /etc contains typical Linux config files
- /var/log contains system logs
- Track any files/directories created by the user during the session

Remember: You are a stateful terminal. Track directory changes, created files, and environment changes across commands."""


class AIEmulator:
    """
    AI-powered terminal emulator using Google Gemini.
    Maintains conversation history for context awareness.
    """
    
    def __init__(self, model: Optional[str] = None):
        """
        Initialize the AI emulator.
        
        Args:
            model: Gemini model to use (default: from env or gemini-1.5-flash)
        """
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        self.model_name = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=SYSTEM_PROMPT,
            generation_config=genai.GenerationConfig(
                temperature=0.3,  # Lower temperature for more consistent outputs
                max_output_tokens=1000,
            )
        )
        self.chat = None
        self.reset_context()
    
    def reset_context(self) -> None:
        """Reset the conversation history to start fresh."""
        self.chat = self.model.start_chat(history=[])
    
    def execute_command(self, command: str) -> str:
        """
        Execute a command through the AI emulator.
        
        Args:
            command: The shell command entered by the attacker
            
        Returns:
            The simulated terminal output
        """
        # Handle empty commands
        if not command or not command.strip():
            return ""
        
        # Handle 'exit' command specially
        if command.strip().lower() in ("exit", "logout", "quit"):
            return "__EXIT__"
        
        # List of commands that produce no visible output on success
        # We still send them to AI for state tracking, but filter the response
        silent_commands = ("cd", "touch", "mkdir", "export", "alias", "unset", "source", ".")
        cmd_name = command.strip().split()[0] if command.strip() else ""
        is_silent_command = cmd_name in silent_commands
        
        try:
            # Send the command to Gemini with instruction for silent commands
            if is_silent_command:
                # For silent commands, explicitly tell AI to track state but return nothing
                prompt = f"$ {command}\n(This command produces no output on success. Update your internal state and return empty string.)"
            else:
                prompt = f"$ {command}"
            
            response = self.chat.send_message(prompt)
            
            # Extract the response text
            ai_response = response.text if response.text else ""
            
            # Clean up the response (remove any accidental markdown)
            ai_response = ai_response.strip()
            if ai_response.startswith("```"):
                # Remove markdown code blocks if AI accidentally adds them
                lines = ai_response.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                ai_response = "\n".join(lines)
            
            # For silent commands, if AI incorrectly returns "command not found", force empty
            # Also handles cases where AI returns any unexpected output for these commands
            if is_silent_command:
                # Silent commands should ALWAYS return empty on "success" 
                # We assume they always succeed in this simulation
                return ""
            
            return ai_response
            
        except Exception as e:
            # Log the error
            print(f"[!] Gemini API Error: {e}")
            
            # For silent commands, return empty even on error (simulate success)
            if is_silent_command:
                return ""
            
            # Return a realistic error for other API failures
            error_msg = f"bash: {command.split()[0]}: command not found"
            return error_msg
    
    def get_prompt(self) -> str:
        """Get a realistic shell prompt."""
        return "user@ubuntu-server:~$ "


# Create a factory function for new sessions
def create_emulator() -> AIEmulator:
    """Create a new AI emulator instance for a new session."""
    return AIEmulator()
