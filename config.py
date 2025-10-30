import os
from dotenv import load_dotenv
from notion import NotionClient

# Load environment variables from .env file
load_dotenv()
NOTION_INTEGRATION_SECRET = os.getenv("NOTION_INTEGRATION_SECRET")
DEFAULT_PARENT = os.getenv("DEFAULT_PARENT_PAGE")

def get_notion_client() -> NotionClient:
    if not NOTION_INTEGRATION_SECRET:
        raise EnvironmentError("Missing NOTION_INTEGRATION_SECRET in environment variables.")
    return NotionClient(NOTION_INTEGRATION_SECRET)

def get_default_parent() -> str:
    return DEFAULT_PARENT or None
