import sys
import argparse

from config import get_notion_client, get_default_parent_id
from render import PageRenderer

TIME_BETWEEN_REQUESTS = 0.33  # Notion API rate limit is 3 requests per second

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

    # Authenticate and initialize Notion API wrapper
    notion = get_notion_client()

    # Extract page ID
    page_id = notion.extract_page_id(args.page)
    if not page_id:
        print("Error: Invalid page URL or ID")
        sys.exit(1)

    # Initialize page renderer
    page_renderer = PageRenderer(notion, page_id, TIME_BETWEEN_REQUESTS)

    # Handle copy mode
    if args.copy:
        # Determine which page to create copy under (either passed as argument, set in env var, or default current page)
        parent_id = args.parent or get_default_parent_id() or page_id
        if not parent_id:
            print("Error: Invalid parent page URL or ID")
            sys.exit(1)
        page_renderer.render_copy(parent_id)
    # Handle in-place mode
    else:
        page_renderer.render_inplace()


if __name__ == "__main__":
    main()
