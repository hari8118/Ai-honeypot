#!/usr/bin/env python3
"""
main.py - SSH Honeypot Entry Point

Starts the AI-powered SSH honeypot server.

Usage:
    python main.py [--port PORT] [--host HOST]

Requirements:
    1. Run 'python generate_keys.py' first to create the host key
    2. Create a '.env' file with your OPENAI_API_KEY
    3. Install dependencies: pip install -r requirements.txt
"""

import argparse
import os
import sys

from dotenv import load_dotenv

# Load environment variables first
load_dotenv()


def check_prerequisites() -> bool:
    """Check that all prerequisites are met."""
    errors = []
    
    # Check for Gemini API key
    if not os.getenv("GEMINI_API_KEY"):
        errors.append(
            "GEMINI_API_KEY not set. Create a .env file with your API key.\n"
            "  Example: GEMINI_API_KEY=your-key-here"
        )
    
    # Check for host key
    if not os.path.exists("host_key.pem"):
        errors.append(
            "Host key not found. Generate one with:\n"
            "  python generate_keys.py"
        )
    
    if errors:
        print("[!] Prerequisites check failed:\n")
        for error in errors:
            print(f"  ❌ {error}\n")
        return False
    
    return True


def print_banner() -> None:
    """Print the honeypot banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║     🍯 Generative AI SSH Honeypot 🍯                          ║
║                                                               ║
║     AI-powered fake SSH server for security research          ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def main() -> int:
    """Main entry point."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="AI-powered SSH Honeypot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                    # Start on default port 2222
    python main.py --port 22          # Start on port 22 (requires root/admin)
    python main.py --host 127.0.0.1   # Listen only on localhost
        """
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=int(os.getenv("HONEYPOT_PORT", "2222")),
        help="Port to listen on (default: 2222)"
    )
    parser.add_argument(
        "--host", "-H",
        type=str,
        default=os.getenv("HONEYPOT_HOST", "0.0.0.0"),
        help="Host/IP to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--key", "-k",
        type=str,
        default="host_key.pem",
        help="Path to host key file (default: host_key.pem)"
    )
    
    args = parser.parse_args()
    
    # Print banner
    print_banner()
    
    # Check prerequisites
    if not check_prerequisites():
        return 1
    
    print("[*] Configuration:")
    print(f"    Host: {args.host}")
    print(f"    Port: {args.port}")
    print(f"    Key:  {args.key}")
    print(f"    Model: {os.getenv('GEMINI_MODEL', 'gemini-1.5-flash')}")
    print()
    
    # Import and start the server
    try:
        from ssh_server import HoneypotServer
        
        server = HoneypotServer(
            host=args.host,
            port=args.port,
            host_key_path=args.key
        )
        
        server.start()
        
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
        return 0
    except FileNotFoundError as e:
        print(f"[!] {e}")
        return 1
    except PermissionError as e:
        print(f"[!] {e}")
        return 1
    except Exception as e:
        print(f"[!] Fatal error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
