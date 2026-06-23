# Koha Library Manager MCP Server

This is an MCP (Model Context Protocol) server that exposes the read-only REST endpoints of the **LibAPI** backend as semantic tools to LLMs.

---

## 🛠️ Configuration & Setup

### 1. Create a Virtual Environment & Install Dependencies
Navigate to the directory and set up Python dependencies:
```bash
cd /home/aparichit/LibAPI/mcp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Update the `.env` file to match your LibAPI location:
```env
# LibAPI connection settings
LIBAPI_URL=http://localhost:8765
LIBAPI_KEY=libapi-secret-change-me-in-prod
```

---

## ⚙️ Running the MCP Server

### Mode A: Local Client Stdio Mode (Default)
In this mode, the server communicates over standard input/output (`stdio`). This is designed to be executed directly by desktop clients (such as Claude Desktop).
```bash
cd /home/aparichit/LibAPI/mcp
source .venv/bin/activate
python3 mcp_server.py
```

### Mode B: Expose as an OpenAPI Web Service for OpenWebUI (using `mcpo`)
**OpenWebUI** is a web-based, multi-tenant app that cannot launch local standard input/output scripts directly. The standard way to expose your MCP server to OpenWebUI is by wrapping it in an OpenAPI proxy using **`mcpo`**.

`mcpo` runs your stdio server inside a container/process and translates it into standard, web-accessible HTTP/REST endpoints with an automatically generated OpenAPI schema.

1. **Verify your configuration:** Ensure **[mcpo_config.json](file:///home/aparichit/LibAPI/mcp/mcpo_config.json)** contains the correct path to python and `mcp_server.py`.
2. **Start the `mcpo` proxy:**
   Run the proxy directly using the config file:
   ```bash
   cd /home/aparichit/LibAPI/mcp
   mcpo --config mcpo_config.json --port 8000
   ```
   *(Alternatively, if running via `uvx`: `uvx mcpo --config mcpo_config.json --port 8000`)*.

3. **Exposed Endpoints:**
   - **Interactive API Docs (Swagger):** `http://<server-ip>:8000/docs`
   - **OpenAPI Schema (JSON):** `http://<server-ip>:8000/openapi.json`

---

## 🤖 Integrating with LLM Clients

### 1. Claude Desktop (Local stdio)
To integrate the stdio server directly, add this block to your Claude Desktop config (typically `~/.config/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "koha-library": {
      "command": "/home/aparichit/LibAPI/.venv/bin/python3",
      "args": [
        "/home/aparichit/LibAPI/mcp/mcp_server.py"
      ],
      "env": {
        "LIBAPI_URL": "http://localhost:8765",
        "LIBAPI_KEY": "libapi-secret-change-me-in-prod"
      }
    }
  }
}
```

### 2. OpenWebUI Integration (via `mcpo` OpenAPI Proxy)
Once `mcpo` is running and exposing your endpoints on port `8000`:
1. Open **OpenWebUI** in your browser.
2. Go to **Admin Panel > Settings > Connections**.
3. Under the **OpenAPI / WebUI Tools** connections, add a new endpoint:
   - **URL:** `http://<server-ip>:8000/openapi.json` (e.g., `http://11.12.24.137:8000/openapi.json`)
   - **API Key:** *(leave blank unless you set `--api-key` in the `mcpo` command)*
4. Click **Save**. OpenWebUI will parse the tools, and they will be instantly available as Functions/Tools for your chat models!
