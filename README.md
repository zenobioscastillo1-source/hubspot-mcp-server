# HubSpot Contacts MCP Server

A [Model Context Protocol](https://modelcontextprotocol.io) server that wraps HubSpot's CRM v3 Contacts API. Once connected to an MCP client like Claude Desktop or Claude Code, it lets an AI assistant list, read, create, update, and search HubSpot contacts in plain language — no manual API calls required. Built with the official `mcp` Python SDK (`FastMCP`) and `httpx`, communicating over the standard local `stdio` transport.

## Available tools

| Tool | What it does | Parameters |
| --- | --- | --- |
| `list_contacts` | List contacts from HubSpot | `limit` (optional, default `10`) |
| `get_contact` | Fetch a single contact by ID | `contact_id` (required) |
| `create_contact` | Create a new contact | `email`, `firstname`, `lastname` (all required) |
| `update_contact` | Update an existing contact | `contact_id` (required); `email`, `firstname`, `lastname` (optional) |
| `search_contacts` | Free-text search across contacts | `query` (required) |

## Setup

### 1. Get the code

```bash
git clone <your-repo-url>
cd hubspot-mcp-server
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Add your HubSpot token

Open the `.env` file and replace the placeholder with your HubSpot **private app access token**:

```
HUBSPOT_ACCESS_TOKEN=your_token_here
```

To get a token: in HubSpot go to **Settings → Integrations → Private Apps → Create a private app**, grant the **CRM contacts** scopes (`crm.objects.contacts.read` and `crm.objects.contacts.write`), and copy the generated access token.

> The `.env` file is git-ignored so your token never gets committed.

## Running the server

```bash
python server.py
```

The server starts and waits silently for an MCP client to connect over stdio — that's expected. You normally don't run it by hand; your MCP client launches it for you (see below). Stop it with `Ctrl+C`.

## Connecting to Claude Desktop / Claude Code

Add the following to your `claude_desktop_config.json`.

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "hubspot-contacts": {
      "command": "d:\\RJ Outputs!\\Nerumi-Workflows\\My-First-MCP\\hubspot-mcp-server\\.venv\\Scripts\\python.exe",
      "args": [
        "d:\\RJ Outputs!\\Nerumi-Workflows\\My-First-MCP\\hubspot-mcp-server\\server.py"
      ]
    }
  }
}
```

Point `command` at the Python interpreter inside this project's `.venv` so the server runs with its installed dependencies. After saving, fully restart Claude Desktop. The `hubspot-contacts` tools will then be available to the assistant.

> **macOS / Linux note:** use forward-slash paths, e.g.
> `"command": "/path/to/hubspot-mcp-server/.venv/bin/python"` and
> `"args": ["/path/to/hubspot-mcp-server/server.py"]`.

## Project structure

```
hubspot-mcp-server/
├── .env              # HUBSPOT_ACCESS_TOKEN=your_token_here (git-ignored)
├── server.py         # MCP server with all 5 contact tools
├── requirements.txt  # mcp, httpx, python-dotenv
└── README.md         # This file
```

## How it works

Every tool calls a shared `_request()` helper that attaches the Bearer token, makes the HTTP call with `httpx`, and returns clean JSON. If HubSpot responds with an error (bad token, missing contact, validation failure) or the network fails, the tool returns a structured `{"error": ...}` message instead of crashing — so the AI client always gets something useful back.
