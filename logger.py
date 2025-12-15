#!/usr/bin/env python3
"""
logger.py - Honeypot Logging Utility

Provides structured JSON logging for all honeypot sessions and commands.
Each log entry contains: session_id, ip, timestamp, command, response.
"""

import json
import os
import threading
from datetime import datetime
from typing import Optional


class HoneypotLogger:
    """
    Thread-safe JSON logger for honeypot events.
    Appends structured log entries to a JSON file.
    """
    
    def __init__(self, log_file: str = "honeypot_logs.json"):
        """
        Initialize the logger.
        
        Args:
            log_file: Path to the JSON log file
        """
        self.log_file = log_file
        self._lock = threading.Lock()
        self._ensure_log_file_exists()
    
    def _ensure_log_file_exists(self) -> None:
        """Create the log file with an empty JSON array if it doesn't exist."""
        if not os.path.exists(self.log_file):
            with open(self.log_file, "w") as f:
                json.dump([], f)
    
    def _read_logs(self) -> list:
        """Read existing logs from file."""
        try:
            with open(self.log_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _write_logs(self, logs: list) -> None:
        """Write logs to file."""
        with open(self.log_file, "w") as f:
            json.dump(logs, f, indent=2)
    
    def log_event(
        self,
        session_id: str,
        ip_address: str,
        event_type: str,
        command: Optional[str] = None,
        response: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None
    ) -> None:
        """
        Log a honeypot event.
        
        Args:
            session_id: Unique identifier for the session
            ip_address: Client's IP address
            event_type: Type of event (connection, command, disconnection, auth)
            command: Command entered by attacker (optional)
            response: AI-generated response (optional)
            username: Username used in auth attempt (optional)
            password: Password used in auth attempt (optional)
        """
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "session_id": session_id,
            "ip_address": ip_address,
            "event_type": event_type,
        }
        
        if command is not None:
            entry["command"] = command
        if response is not None:
            entry["response"] = response
        if username is not None:
            entry["username"] = username
        if password is not None:
            entry["password"] = password
        
        with self._lock:
            logs = self._read_logs()
            logs.append(entry)
            self._write_logs(logs)
    
    def log_connection(self, session_id: str, ip_address: str) -> None:
        """Log a new connection."""
        self.log_event(session_id, ip_address, "connection")
        print(f"[+] New connection from {ip_address} (Session: {session_id[:8]}...)")
    
    def log_auth_attempt(
        self, 
        session_id: str, 
        ip_address: str, 
        username: str, 
        password: str
    ) -> None:
        """Log an authentication attempt."""
        self.log_event(
            session_id, 
            ip_address, 
            "auth_attempt",
            username=username,
            password=password
        )
        print(f"[*] Auth attempt: {username}:{password} from {ip_address}")
    
    def log_command(
        self, 
        session_id: str, 
        ip_address: str, 
        command: str, 
        response: str
    ) -> None:
        """Log a command and its response."""
        self.log_event(session_id, ip_address, "command", command=command, response=response)
        print(f"[CMD] {ip_address}: {command}")
    
    def log_disconnection(self, session_id: str, ip_address: str) -> None:
        """Log a client disconnection."""
        self.log_event(session_id, ip_address, "disconnection")
        print(f"[-] Disconnected: {ip_address} (Session: {session_id[:8]}...)")


# Global logger instance
logger = HoneypotLogger()
