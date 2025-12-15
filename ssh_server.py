#!/usr/bin/env python3
"""
ssh_server.py - Paramiko SSH Server Interface

Implements a fake SSH server that accepts all authentication attempts
and redirects commands to the AI emulator.
"""

import socket
import threading
import uuid
from typing import Optional, Tuple

import paramiko

from ai_emulator import AIEmulator, create_emulator
from logger import logger


class HoneypotServerInterface(paramiko.ServerInterface):
    """
    Paramiko server interface that accepts all authentication attempts.
    This is the honeypot's authentication handler.
    """
    
    def __init__(self, client_ip: str, session_id: str):
        self.client_ip = client_ip
        self.session_id = session_id
        self.username = None
        self.password = None
        self.event = threading.Event()
    
    def check_channel_request(self, kind: str, chanid: int) -> int:
        """Allow session channels."""
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
    
    def check_auth_password(self, username: str, password: str) -> int:
        """Accept any username/password combination."""
        self.username = username
        self.password = password
        logger.log_auth_attempt(self.session_id, self.client_ip, username, password)
        return paramiko.AUTH_SUCCESSFUL
    
    def check_auth_publickey(self, username: str, key: paramiko.PKey) -> int:
        """Accept any public key."""
        self.username = username
        return paramiko.AUTH_SUCCESSFUL
    
    def check_channel_shell_request(self, channel: paramiko.Channel) -> bool:
        """Allow shell requests."""
        self.event.set()
        return True
    
    def check_channel_pty_request(
        self, 
        channel: paramiko.Channel,
        term: str,
        width: int,
        height: int,
        pixelwidth: int,
        pixelheight: int,
        modes: bytes
    ) -> bool:
        """Allow PTY requests."""
        return True
    
    def check_channel_exec_request(self, channel: paramiko.Channel, command: bytes) -> bool:
        """Allow exec requests."""
        self.event.set()
        return True
    
    def get_allowed_auths(self, username: str) -> str:
        """Return allowed authentication methods."""
        return "password,publickey"


class HoneypotSession(threading.Thread):
    """
    Handles an individual SSH session in a separate thread.
    Each attacker connection gets its own session with its own AI context.
    """
    
    def __init__(
        self, 
        client_socket: socket.socket, 
        client_address: Tuple[str, int],
        host_key: paramiko.RSAKey
    ):
        super().__init__()
        self.client_socket = client_socket
        self.client_ip = client_address[0]
        self.client_port = client_address[1]
        self.host_key = host_key
        self.session_id = str(uuid.uuid4())
        self.daemon = True  # Thread dies when main program exits
    
    def run(self) -> None:
        """Handle the SSH session."""
        transport = None
        channel = None
        
        try:
            # Set up the transport
            transport = paramiko.Transport(self.client_socket)
            transport.add_server_key(self.host_key)
            transport.local_version = "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.1"
            
            # Create the server interface
            server = HoneypotServerInterface(self.client_ip, self.session_id)
            
            # Start the SSH server
            try:
                transport.start_server(server=server)
            except paramiko.SSHException as e:
                print(f"[!] SSH negotiation failed for {self.client_ip}: {e}")
                return
            
            # Log the connection
            logger.log_connection(self.session_id, self.client_ip)
            
            # Wait for the client to authenticate and request a channel
            channel = transport.accept(timeout=30)
            if channel is None:
                print(f"[!] No channel from {self.client_ip}")
                return
            
            # Wait for the shell request
            server.event.wait(timeout=30)
            if not server.event.is_set():
                print(f"[!] No shell request from {self.client_ip}")
                return
            
            # Create an AI emulator for this session
            try:
                emulator = create_emulator()
            except ValueError as e:
                print(f"[!] Failed to create AI emulator: {e}")
                channel.send(b"System error. Connection closed.\r\n")
                return
            
            # Send welcome banner
            banner = self._get_welcome_banner()
            channel.send(banner.encode())
            
            # Send initial prompt
            prompt = emulator.get_prompt()
            channel.send(prompt.encode())
            
            # Main command loop
            self._handle_commands(channel, emulator)
            
        except paramiko.SSHException as e:
            print(f"[!] SSH error for {self.client_ip}: {e}")
        except socket.error as e:
            print(f"[!] Socket error for {self.client_ip}: {e}")
        except Exception as e:
            print(f"[!] Unexpected error for {self.client_ip}: {e}")
        finally:
            # Clean up
            logger.log_disconnection(self.session_id, self.client_ip)
            if channel:
                try:
                    channel.close()
                except Exception:
                    pass
            if transport:
                try:
                    transport.close()
                except Exception:
                    pass
    
    def _get_welcome_banner(self) -> str:
        """Return a realistic SSH welcome banner."""
        return (
            "Welcome to Ubuntu 22.04.3 LTS (GNU/Linux 5.15.0-91-generic x86_64)\r\n"
            "\r\n"
            " * Documentation:  https://help.ubuntu.com\r\n"
            " * Management:     https://landscape.canonical.com\r\n"
            " * Support:        https://ubuntu.com/advantage\r\n"
            "\r\n"
            "Last login: Mon Dec 15 10:23:45 2024 from 192.168.1.100\r\n"
        )
    
    def _handle_commands(self, channel: paramiko.Channel, emulator: AIEmulator) -> None:
        """Handle incoming commands from the attacker."""
        command_buffer = ""
        
        while True:
            try:
                # Set a timeout for receiving data
                channel.settimeout(300)  # 5 minute timeout
                
                # Receive data
                data = channel.recv(1024)
                if not data:
                    break
                
                # Decode the data
                try:
                    text = data.decode("utf-8")
                except UnicodeDecodeError:
                    text = data.decode("latin-1")
                
                # Process each character
                for char in text:
                    if char == "\r" or char == "\n":
                        # Execute the command
                        if command_buffer.strip():
                            response = emulator.execute_command(command_buffer)
                            
                            # Check for exit command
                            if response == "__EXIT__":
                                channel.send(b"\r\nlogout\r\n")
                                return
                            
                            # Log the command
                            logger.log_command(
                                self.session_id, 
                                self.client_ip, 
                                command_buffer, 
                                response
                            )
                            
                            # Send the response
                            if response:
                                # Ensure proper line endings
                                response = response.replace("\n", "\r\n")
                                channel.send(b"\r\n" + response.encode() + b"\r\n")
                            else:
                                channel.send(b"\r\n")
                        else:
                            channel.send(b"\r\n")
                        
                        # Send new prompt
                        prompt = emulator.get_prompt()
                        channel.send(prompt.encode())
                        command_buffer = ""
                    
                    elif char == "\x7f" or char == "\x08":  # Backspace
                        if command_buffer:
                            command_buffer = command_buffer[:-1]
                            channel.send(b"\x08 \x08")  # Erase character
                    
                    elif char == "\x03":  # Ctrl+C
                        channel.send(b"^C\r\n")
                        prompt = emulator.get_prompt()
                        channel.send(prompt.encode())
                        command_buffer = ""
                    
                    elif char == "\x04":  # Ctrl+D
                        if not command_buffer:
                            channel.send(b"\r\nlogout\r\n")
                            return
                    
                    elif ord(char) >= 32:  # Printable characters
                        command_buffer += char
                        channel.send(char.encode())
            
            except socket.timeout:
                channel.send(b"\r\nConnection timed out.\r\n")
                break
            except Exception as e:
                print(f"[!] Error handling command from {self.client_ip}: {e}")
                break


class HoneypotServer:
    """
    Main SSH honeypot server.
    Listens for connections and spawns session threads.
    """
    
    def __init__(self, host: str = "0.0.0.0", port: int = 2222, host_key_path: str = "host_key.pem"):
        self.host = host
        self.port = port
        self.host_key_path = host_key_path
        self.host_key: Optional[paramiko.RSAKey] = None
        self.server_socket: Optional[socket.socket] = None
        self.running = False
    
    def load_host_key(self) -> None:
        """Load the RSA host key."""
        try:
            self.host_key = paramiko.RSAKey.from_private_key_file(self.host_key_path)
            print(f"[*] Loaded host key from {self.host_key_path}")
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Host key not found at {self.host_key_path}. "
                "Run 'python generate_keys.py' to generate one."
            )
        except paramiko.SSHException as e:
            raise ValueError(f"Invalid host key: {e}")
    
    def start(self) -> None:
        """Start the honeypot server."""
        # Load the host key
        self.load_host_key()
        
        # Create the server socket
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.server_socket.bind((self.host, self.port))
        except PermissionError:
            raise PermissionError(
                f"Cannot bind to port {self.port}. "
                "Try a port > 1024 or run with elevated privileges."
            )
        except OSError as e:
            raise OSError(f"Cannot bind to {self.host}:{self.port}: {e}")
        
        self.server_socket.listen(100)
        self.running = True
        
        print(f"[*] SSH Honeypot listening on {self.host}:{self.port}")
        print("[*] Press Ctrl+C to stop")
        
        # Accept connections
        while self.running:
            try:
                client_socket, client_address = self.server_socket.accept()
                
                # Spawn a new thread for this client
                session = HoneypotSession(client_socket, client_address, self.host_key)
                session.start()
                
            except socket.error as e:
                if self.running:
                    print(f"[!] Socket error: {e}")
            except Exception as e:
                if self.running:
                    print(f"[!] Error accepting connection: {e}")
    
    def stop(self) -> None:
        """Stop the honeypot server."""
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        print("\n[*] Honeypot stopped")
