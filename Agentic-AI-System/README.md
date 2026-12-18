# Agentic AI System

This Flask application uses Groq to select a calculator or a Linux server status tool. MySQL stores the request, answer and tool name.

## Deployment files

- `app.py` contains the web interface, agent and tools.
- `requirements.txt` lists the Python packages.
- `schema.sql` defines the history table. Import it into a fresh database because it replaces the table.
- `agentic-ai.service` runs Gunicorn on the loopback interface.
- `nginx.conf` forwards HTTP requests to Gunicorn.

The deployment uses a dedicated Linux account named `agentapp` and a local MySQL account named `agentuser` with SELECT and INSERT on `agentic_db.history`. Set GROQ_API_KEY and DB_PASSWORD in a root-only /etc/agentic-ai.env file outside this repository. Keep browser access restricted to a trusted network. The sample does not provide login or TLS.

## Demo

Ask “Calculate 25 multiplied by 8” and check for 200. Then ask “Show me the server disk usage” and check that both requests appear in the history.
