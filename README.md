# LibAPI

LibAPI is a custom, read-only REST API wrapper built on **FastAPI** that exposes library data from a remote Koha ILS database to chatbots or external agents. It connects securely to the remote Koha MariaDB instance using an automated **SSH Tunnel** inside the application lifespan.

---

## 🏗️ Architecture

```
                                              ┌──────────────────────────────┐
                                              │      Remote Koha Server      │
                                              │      (172.19.121.154)        │
┌─────────────────┐       ┌────────────┐      │  ┌────────────┐              │
│ Chatbot / Client│ ─────►│   LibAPI   │ ═════╪═►│ SSH Daemon │ (Port 22)    │
│  (X-API-Key)    │       │ (Port 8765)│      │  └─────┬──────┘              │
└─────────────────┘       └────────────┘      │        │ (Internal Tunnel)   │
                                              │  ┌─────▼──────┐              │
                                              │  │  MariaDB   │ (Port 3306)  │
                                              │  └────────────┘              │
                                              └──────────────────────────────┘
```

- **Authentication:** All requests must include a valid API key in the `X-API-Key` header.
- **Connection Security:** Uses `sshtunnel` to forward a local port to the remote MySQL socket. 
- **DB Integrity:** Connects using a dedicated read-only database user (`libapi_ro`) with `SELECT` permissions.

---

## ⚙️ Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.10+ installed and the required libraries.

```bash
cd /home/aparichit/LibAPI
pip install -r requirements.txt
```

### 2. SSH Key Configuration
Ensure the SSH private key used to connect to the remote host has the correct permissions:
```bash
chmod 600 ~/.ssh/id_amma
```

### 3. Environment Variables
Configure your credentials in the `.env` file located in the root of the project:

```env
# SSH Tunnel config
SSH_HOST=172.19.121.154
SSH_USER=amma
SSH_KEY=~/.ssh/id_amma
LOCAL_TUNNEL_PORT=3307

# MySQL (koha_library DB via tunnel)
DB_HOST=127.0.0.1
DB_PORT=3307
DB_NAME=koha_library
DB_USER=libapi_ro
DB_PASS=LibAPI_ReadOnly@2026

# API Auth
API_KEY=libapi-secret-change-me-in-prod
```

---

## 🚀 Running the Server

### Start in Development Mode (Auto-Reloading)
Run this command from the `/home/aparichit/LibAPI` directory:
```bash
python3 -m uvicorn main:app --host 0.0.0.0 --port 8765 --reload
```

### Start in Production (Background Task)
To run the server in the background, you can use `nohup`:
```bash
nohup python3 -m uvicorn main:app --host 0.0.0.0 --port 8765 > uvicorn.log 2>&1 &
```

---

## 📖 API Documentation

Once the server is running, interactive API docs (Swagger UI) are available at:
- **Local:** `http://localhost:8765/docs`
- **Network:** `http://SUSHANKYA:8765/docs` or `http://11.12.24.137:8765/docs`

---

## 🧪 Testing and Verification

Verify that the server is working by executing the following terminal commands:

```bash
API="http://localhost:8765"
KEY="libapi-secret-change-me-in-prod"

# 1. Health check (no auth needed)
curl -i "$API/health"

# 2. Get overall library statistics
curl -s -H "X-API-Key: $KEY" "$API/library/stats" | python3 -m json.tool

# 3. Search catalog
curl -s -H "X-API-Key: $KEY" "$API/catalog/search?q=computer" | python3 -m json.tool

# 4. Search patrons by name
curl -s -H "X-API-Key: $KEY" "$API/patrons/search?name=Ayyappadas" | python3 -m json.tool
```
