import os
from dotenv import load_dotenv

load_dotenv()

SSH_HOST       = os.getenv("SSH_HOST", "amma")
SSH_USER       = os.getenv("SSH_USER", "hirthikbalaji")
SSH_KEY        = os.path.expanduser(os.getenv("SSH_KEY", "~/.ssh/id_rsa"))
LOCAL_TUNNEL_PORT = int(os.getenv("LOCAL_TUNNEL_PORT", 3307))

DB_HOST        = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT        = int(os.getenv("DB_PORT", LOCAL_TUNNEL_PORT))
DB_NAME        = os.getenv("DB_NAME", "koha_library")
DB_USER        = os.getenv("DB_USER", "libapi_ro")
DB_PASS        = os.getenv("DB_PASS", "")

API_KEY        = os.getenv("API_KEY", "libapi-secret-change-me-in-prod")

# Rate limiting configuration
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", 120))
RATE_LIMIT_WINDOW   = int(os.getenv("RATE_LIMIT_WINDOW", 60))

