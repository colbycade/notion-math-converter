import sys
import argparse

from config import get_notion_client, get_default_parent_id
from render import PageRenderer

def main():
    # Parse cli arguments
    parser = argparse.ArgumentParser(
        description="Convert text in KaTeX notation ($...$, $$...$$) to Notion equations"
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
        "--recursive",
        action="store_true",
        help="Recursively render equations in subpages (in-place mode only)"
        # Creating copies of subpages would be much more complicated and doesn't really make sense to do in most cases.
        # The copy option exists primarily as an alternative to the rate limits of in-place modification,
        # and it would be a pain to copy over every created page copy into the originals.
    )
    parser.add_argument(
        "--parent",
        help="Parent page URL or ID to copy page into (defaults to DEFAULT_PARENT_ID env var if set, else current page)"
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
    page_renderer = PageRenderer(notion, page_id, args.recursive)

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
