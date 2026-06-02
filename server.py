"""HubSpot CRM Contacts MCP Server.

Wraps HubSpot's CRM v3 Contacts API as MCP tools so an AI client
(Claude Desktop, Claude Code, etc.) can list, read, create, update,
and search contacts over a stdio transport.
"""

import os
from typing import Any

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load HUBSPOT_ACCESS_TOKEN from the .env file sitting next to this script.
load_dotenv()

HUBSPOT_ACCESS_TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
BASE_URL = "https://api.hubapi.com/crm/v3/objects/contacts"

# The contact properties we care about for this learning project.
CONTACT_PROPERTIES = ["email", "firstname", "lastname"]

mcp = FastMCP("hubspot-contacts")


def _headers() -> dict[str, str]:
    """Build the auth headers, failing loudly if the token is missing."""
    if not HUBSPOT_ACCESS_TOKEN:
        raise RuntimeError(
            "HUBSPOT_ACCESS_TOKEN is not set. Add it to your .env file."
        )
    return {
        "Authorization": f"Bearer {HUBSPOT_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }


async def _request(method: str, url: str, **kwargs: Any) -> dict[str, Any]:
    """Make an HTTP request to HubSpot and return parsed JSON or an error dict.

    Never raises on an API error — instead returns a dict with an ``error``
    key so the calling tool can hand a useful message back to the model.
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method, url, headers=_headers(), **kwargs
            )
    except RuntimeError as exc:
        # Missing token, surfaced from _headers().
        return {"error": str(exc)}
    except httpx.RequestError as exc:
        return {"error": f"Network error talking to HubSpot: {exc}"}

    if response.is_success:
        # 204 No Content has no body to parse.
        if not response.content:
            return {"success": True}
        return response.json()

    # HubSpot returns a JSON error body most of the time; fall back to text.
    try:
        detail = response.json()
    except ValueError:
        detail = response.text
    return {
        "error": f"HubSpot API returned {response.status_code}",
        "detail": detail,
    }


@mcp.tool()
async def list_contacts(limit: int = 10) -> dict[str, Any]:
    """List contacts from HubSpot.

    Args:
        limit: Maximum number of contacts to return (default 10).
    """
    params = {"limit": limit, "properties": ",".join(CONTACT_PROPERTIES)}
    return await _request("GET", BASE_URL, params=params)


@mcp.tool()
async def get_contact(contact_id: str) -> dict[str, Any]:
    """Get a single HubSpot contact by its ID.

    Args:
        contact_id: The HubSpot object ID of the contact.
    """
    params = {"properties": ",".join(CONTACT_PROPERTIES)}
    return await _request("GET", f"{BASE_URL}/{contact_id}", params=params)


@mcp.tool()
async def create_contact(
    email: str, firstname: str, lastname: str
) -> dict[str, Any]:
    """Create a new HubSpot contact.

    Args:
        email: The contact's email address.
        firstname: The contact's first name.
        lastname: The contact's last name.
    """
    payload = {
        "properties": {
            "email": email,
            "firstname": firstname,
            "lastname": lastname,
        }
    }
    return await _request("POST", BASE_URL, json=payload)


@mcp.tool()
async def update_contact(
    contact_id: str,
    email: str | None = None,
    firstname: str | None = None,
    lastname: str | None = None,
) -> dict[str, Any]:
    """Update an existing HubSpot contact.

    Only the fields you pass are changed; omit a field to leave it untouched.

    Args:
        contact_id: The HubSpot object ID of the contact to update.
        email: New email address (optional).
        firstname: New first name (optional).
        lastname: New last name (optional).
    """
    properties = {
        key: value
        for key, value in {
            "email": email,
            "firstname": firstname,
            "lastname": lastname,
        }.items()
        if value is not None
    }
    if not properties:
        return {"error": "Nothing to update — provide at least one field."}

    payload = {"properties": properties}
    return await _request("PATCH", f"{BASE_URL}/{contact_id}", json=payload)


@mcp.tool()
async def search_contacts(query: str) -> dict[str, Any]:
    """Search HubSpot contacts by a free-text query string.

    Matches against default searchable properties such as name and email.

    Args:
        query: The text to search for.
    """
    payload = {
        "query": query,
        "limit": 10,
        "properties": CONTACT_PROPERTIES,
    }
    return await _request("POST", f"{BASE_URL}/search", json=payload)


if __name__ == "__main__":
    # stdio is the standard transport for local MCP servers.
    mcp.run(transport="stdio")
