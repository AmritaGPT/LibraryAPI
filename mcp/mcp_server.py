import os
import json
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load configuration from environment or .env file
load_dotenv()

LIBAPI_URL = os.getenv("LIBAPI_URL", "http://localhost:8765").rstrip("/")
LIBAPI_KEY = os.getenv("LIBAPI_KEY", "libapi-secret-change-me-in-prod")

# Initialize FastMCP Server
mcp = FastMCP(
    "Koha Library Manager",
    host=os.getenv("MCP_HOST", "0.0.0.0"),
    port=int(os.getenv("MCP_PORT", "8000")),
)

# Setup HTTPX synchronous client
client = httpx.Client(
    headers={
        "X-API-Key": LIBAPI_KEY,
        "Accept": "application/json"
    },
    timeout=15.0
)

# Helper function to format responses
def _format_response(response: httpx.Response) -> str:
    try:
        response.raise_for_status()
        return json.dumps(response.json(), indent=2)
    except httpx.HTTPStatusError as e:
        return f"HTTP Error {response.status_code}: {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ── Patrons Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
def search_patrons(name: str = None, cardnumber: str = None, email: str = None) -> str:
    """
    Search for library patrons by name (partial), card number (exact), or email (partial).
    Provide at least one parameter.
    """
    params = {}
    if name:
        params["name"] = name
    if cardnumber:
        params["cardnumber"] = cardnumber
    if email:
        params["email"] = email
        
    if not params:
        return "Error: Provide at least one search parameter: name, cardnumber, or email."
        
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/search", params=params)
        return _format_response(r)
    except Exception as e:
        return f"Failed to execute search: {str(e)}"


@mcp.tool()
def get_patron_profile(patron_id: int) -> str:
    """Get profile details for a library patron by their patron ID."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get patron: {str(e)}"


@mcp.tool()
def get_patron_checkouts(patron_id: int) -> str:
    """Get list of books currently checked out by a patron."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}/checkouts")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get checkouts: {str(e)}"


@mcp.tool()
def get_patron_history(patron_id: int, limit: int = 50) -> str:
    """Get checkout history (past returned books) for a patron."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}/history", params={"limit": limit})
        return _format_response(r)
    except Exception as e:
        return f"Failed to get history: {str(e)}"


@mcp.tool()
def get_patron_holds(patron_id: int) -> str:
    """Get active holds and reservation requests for a patron."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}/holds")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get holds: {str(e)}"


@mcp.tool()
def get_patron_fines(patron_id: int, outstanding_only: bool = True) -> str:
    """Get outstanding fines and financial account lines for a patron."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}/fines", params={"outstanding_only": outstanding_only})
        return _format_response(r)
    except Exception as e:
        return f"Failed to get fines: {str(e)}"


@mcp.tool()
def get_patron_bookings(patron_id: int) -> str:
    """Get room or item bookings associated with a patron."""
    try:
        r = client.get(f"{LIBAPI_URL}/patrons/{patron_id}/bookings")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get bookings: {str(e)}"


# ── Catalog Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
def search_catalog(
    q: str = None,
    title: str = None,
    author: str = None,
    isbn: str = None,
    subject: str = None,
    page: int = 1,
    per_page: int = 20
) -> str:
    """
    Search the library catalog for books. Provide at least one criteria:
    - q: keyword search in title or notes
    - title: specific book title
    - author: author name
    - isbn: standard ISBN identifier
    - subject: subject keywords
    """
    params = {"page": page, "per_page": per_page}
    if q:
        params["q"] = q
    if title:
        params["title"] = title
    if author:
        params["author"] = author
    if isbn:
        params["isbn"] = isbn
    if subject:
        params["subject"] = subject
        
    if len(params) <= 2:
        return "Error: Provide at least one search query parameter."
        
    try:
        r = client.get(f"{LIBAPI_URL}/catalog/search", params=params)
        return _format_response(r)
    except Exception as e:
        return f"Failed to execute catalog search: {str(e)}"


@mcp.tool()
def get_book_details(biblio_id: int) -> str:
    """Get full bibliographic record metadata of a book by its biblio ID."""
    try:
        r = client.get(f"{LIBAPI_URL}/catalog/{biblio_id}")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get book details: {str(e)}"


@mcp.tool()
def get_book_availability(biblio_id: int) -> str:
    """Get real-time barcode level item availability for a book."""
    try:
        r = client.get(f"{LIBAPI_URL}/catalog/{biblio_id}/availability")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get book availability: {str(e)}"


# ── Library Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
def get_library_info() -> str:
    """Get metadata about library branches, addresses, contacts, and websites."""
    try:
        r = client.get(f"{LIBAPI_URL}/library/info")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get library info: {str(e)}"


@mcp.tool()
def get_library_stats() -> str:
    """Get overall library-wide aggregate statistics (counts of patrons, checkout, holds)."""
    try:
        r = client.get(f"{LIBAPI_URL}/library/stats")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get library stats: {str(e)}"


@mcp.tool()
def get_overdue_items() -> str:
    """Get lists of all currently overdue item checkouts in the library system."""
    try:
        r = client.get(f"{LIBAPI_URL}/library/overdue")
        return _format_response(r)
    except Exception as e:
        return f"Failed to get overdue items: {str(e)}"


if __name__ == '__main__':
    # Start the FastMCP server
    # Runs over stdin/stdout by default, or as a web service if MCP_TRANSPORT is set
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport in ("sse", "streamable-http"):
        print(f"Exposing Koha Library MCP as a {transport.upper()} web service on {mcp.settings.host}:{mcp.settings.port}")
    mcp.run(transport=transport)
