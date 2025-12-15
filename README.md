# 🍯 AI-Powered SSH Honeypot

An intelligent SSH honeypot that uses **Google Gemini AI** to simulate a realistic Linux terminal, capturing attacker commands and behavior for security research.

## ✨ Features

- **AI-Powered Terminal Emulation**: Uses Gemini 2.5 Flash to generate realistic Linux responses
- **Accepts Any Credentials**: Logs all authentication attempts (username/password)
- **Session Context**: AI maintains state across commands (directory changes, created files)
- **Command Logging**: All commands and responses logged to JSON for analysis
- **Realistic Environment**: Simulates Ubuntu 22.04 LTS with realistic system info

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your Gemini API key
```

### 3. Generate Host Key
```bash
python generate_keys.py
```

### 4. Start the Honeypot
```bash
python main.py --port 2222
```

### 5. Test Connection
```bash
ssh anyuser@localhost -p 2222
# Enter any password when prompted
```

## 📁 Project Structure

```
honeypot/
├── main.py           # Entry point - starts the server
├── ssh_server.py     # Paramiko SSH server implementation
├── ai_emulator.py    # Gemini AI terminal emulator
├── logger.py         # JSON logging for commands/sessions
├── generate_keys.py  # RSA host key generator
├── .env              # Configuration (API keys, port)
└── honeypot_logs.json # Captured attacker activity
```

## ⚙️ Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | *required* | Your Google AI Studio API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use |
| `HONEYPOT_PORT` | `2222` | Port to listen on |
| `HONEYPOT_HOST` | `0.0.0.0` | Host/IP to bind to |

## 📊 Log Analysis

Logs are saved to `honeypot_logs.json` with entries for:
- **Connections**: IP address, timestamp
- **Authentication**: Username/password attempts
- **Commands**: Full command and AI response
- **Disconnections**: Session duration

## ⚠️ Legal Disclaimer

This tool is for **security research and educational purposes only**. Ensure you have proper authorization before deploying. The authors are not responsible for misuse.

## 📜 License

MIT License
