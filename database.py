import atexit
import logging
import paramiko
# Paramiko 4.0.0 compatibility fix for sshtunnel (which still references DSSKey)
if not hasattr(paramiko, 'DSSKey'):
    paramiko.DSSKey = paramiko.RSAKey
from sshtunnel import SSHTunnelForwarder
from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool
from config import SSH_HOST, SSH_USER, SSH_KEY, LOCAL_TUNNEL_PORT, DB_HOST, DB_NAME, DB_USER, DB_PASS

logger = logging.getLogger(__name__)

_tunnel: SSHTunnelForwarder | None = None
_engine = None


def _start_tunnel() -> SSHTunnelForwarder:
    """Open SSH tunnel: localhost:LOCAL_TUNNEL_PORT -> amma:3306"""
    tunnel = SSHTunnelForwarder(
        SSH_HOST,
        ssh_username=SSH_USER,
        ssh_pkey=SSH_KEY,
        remote_bind_address=("127.0.0.1", 3306),
        local_bind_address=("127.0.0.1", LOCAL_TUNNEL_PORT),
    )
    tunnel.start()
    logger.info(f"SSH tunnel open: localhost:{tunnel.local_bind_port} -> {SSH_HOST}:3306")
    return tunnel


def get_engine():
    global _tunnel, _engine

    if _engine is not None:
        return _engine

    # Start tunnel
    _tunnel = _start_tunnel()

    import pymysql
    bind_port = _tunnel.local_bind_port

    def _creator():
        return pymysql.connect(
            host="127.0.0.1",
            port=bind_port,
            user=DB_USER,
            password=DB_PASS,
            database=DB_NAME,
            charset="utf8mb4",
        )

    _engine = create_engine(
        "mysql+pymysql://",
        creator=_creator,
        poolclass=QueuePool,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=300,
    )
    logger.info("SQLAlchemy engine created")
    return _engine


def close_tunnel():
    global _tunnel, _engine
    if _engine:
        _engine.dispose()
        _engine = None
    if _tunnel and _tunnel.is_active:
        _tunnel.stop()
        logger.info("SSH tunnel closed")
        _tunnel = None


atexit.register(close_tunnel)


def db_conn():
    """Yield a DB connection — use as a FastAPI dependency."""
    engine = get_engine()
    with engine.connect() as conn:
        yield conn
