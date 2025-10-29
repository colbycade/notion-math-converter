import os
import sys
import argparse
from dotenv import load_dotenv

from notion import NotionAPI
from render import PageRenderer

# --- CONFIG ---
load_dotenv()
NOTION_INTEGRATION_SECRET = os.getenv("NOTION_INTEGRATION_SECRET")
COPY_PARENT_PAGE_ID = os.getenv("DEFAULT_PARENT_ID")
TIME_BETWEEN_REQUESTS = 0.33   # to prevent rate limiting (Notion allows 3 requests per second)

def main():
    # Parse cli arguments
    parser = argparse.ArgumentParser(
        description="Convert LaTeX notation ($...$, $$...$$) to Notion equations"
    )
    parser.add_argument(
        "page",
        help="Notion page URL or ID"
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Create a converted copy instead of modifying in-place"
    )
    parser.add_argument(
        "--parent",
        help="Parent page URL or ID for copy (defaults to DEFAULT_PARENT_ID env var if set, else current page)"
    )
    args = parser.parse_args()

    # Initialize Notion API wrapper
    notion = NotionAPI(NOTION_API_KEY)

    # Extract page ID
    page_id = NotionAPI.extract_page_id(args.page)
    if not page_id:
        print("Error: Invalid page URL or ID")
        sys.exit(1)

    # Initialize page renderer
    page = PageRenderer(notion, page_id, TIME_BETWEEN_REQUESTS)

    # Handle copy mode
    if args.copy:
        # Determine which page to create copy under (either passed as argument, set in env var, or default current page)
        parent_id = args.parent or COPY_PARENT_PAGE_ID or page_id
        if not parent_id:
            print("Error: Invalid parent page URL or ID")
            sys.exit(1)
        page.render_copy(notion, page_id, parent_id)
    # Handle in-place mode
    else:
        page.render_inplace(notion, page_id)


if __name__ == "__main__":
    main()
