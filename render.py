import re
import time

from copy import deepcopy
from notion import NotionClient

class PageRenderer:
    """Performs KaTeX rendering on a Notion page either in-place or in a copy."""

    def __init__(self, notion: NotionClient, page_id: str, recursive: bool = False):
        self.notion = notion
        self.page_id = page_id
        self.recursive = recursive
        self.time_between_requests = NotionClient.TIME_BETWEEN_REQUESTS
        self.page_object = self.notion.get_page(page_id)
        self.page_title = self.notion.get_page_title(page_id)

    def render_inplace(self):
        """
        Render KaTeX in place on the page.
        - Only updates blocks that contain unrendered KaTeX.
        - Requires separate API call for each block, so speed is limited by Notion's rate limit of ~3 requests per second.
        """
        print(f"Processing page in-place: {self.page_id}")

        # Process each top-level block in the page
        for block in self.notion.get_children(self.page_id):
            self._process_block_inplace(block)

    def render_copy(self, parent_id: str, copy_title: str = None):
        """
        Create a copy of the page with rendered KaTeX.
        - Requires only one API call to create the final page.
        :param parent_id: ID of the parent page to create the copy under (inserts at bottom of page)
        :param copy_title: Title of the copy page (defaults to "Page Title Copy")
        """

        # Determine title to give copied page
        if not copy_title:
            copy_title = f"{self.page_title} Copy"
        parent_title = self.notion.get_page_title(parent_id)
        print(f"Creating rendered copy of '{self.page_title}' under parent '{parent_title}' with title '{copy_title}'")

        # Copy and transform each top-level block in the page
        original_blocks = self.notion.get_children(self.page_id)
        transformed_blocks = []
        for block in original_blocks:
            # Skip subpages
            if block["type"] == "child_page":
                continue
            transformed_block = self._copy_and_transform_block(block)
            transformed_blocks.append(transformed_block)

        if len(transformed_blocks) == 0:
            print("No top-level blocks to transform, exiting without creating copy.")
            return
        print(f"Transformed {len(transformed_blocks)} top-level blocks")

        # Create a new page with the transformed blocks as its content
        new_page = self.notion.create_page(parent_id, copy_title, transformed_blocks)
        print(f"Created new page: https://notion.so/{new_page['id'].replace('-', '')}")

    def _process_block_inplace(self, block: list[dict]) -> None:
        """
        Replace any raw KaTeX within the given block with Notion equations.
        Recursively processes any nested blocks.
        :param block: The block to process
        """

        block_id = block["id"]
        block_type = block["type"]

        # Handle blocks with rich text
        if block_type in RICH_TEXT_BLOCK_TYPES:
            rich_text = block[block_type].get("rich_text", [])

            if rich_text:
                # Check if it's a block equation
                expression = is_block_equation(rich_text)
                if expression is not None:
                    # Leave empty/whitespace-only equations as text (I think this makes the most sense)
                    if expression:
                        self._replace_with_block_equation(block, expression)
                    return

                # Convert inline equations
                modified, new_rich_text = convert_inline_equations(rich_text)
                if modified:
                    try:
                        self.notion.update_block(
                            block_id,
                            {block_type: {"rich_text": new_rich_text}}
                        )
                        print(f"Updated inline equations in {block_id}")
                        time.sleep(self.time_between_requests)
                    except Exception as e:
                        print(f"Failed updating {block_id}: {e}")

        # Handle table rows (cells aren't child blocks)
        if block_type == "table_row":
            self._process_table_row_inplace(block)
            return

        # Handle subpages
        if block_type == "child_page":
            child_page_title = self.notion.get_page_title(block_id)  # page id = block id
            if not self.recursive:
                print(f"Skipping subpage '{child_page_title}'")
                return
            print(f"Processing subpage '{child_page_title}' in-place...")

        # Recurse into children
        if block.get("has_children"):
            for child in self.notion.get_children(block_id):
                self._process_block_inplace(child)

    def _process_table_row_inplace(self, block: dict):
        """
        Process a table_row block's cells for inline math.
        Because individual cells aren't child blocks, we update the whole row.
        :param block: table row block
        """
        block_id = block["id"]
        cells = block["table_row"]["cells"]
        modified = False
        new_cells = []

        for cell in cells:
            # Each cell is a list of rich_text spans
            cell_modified, new_rich = convert_inline_equations(cell)
            new_cells.append(new_rich)
            if cell_modified:
                modified = True

        if modified:
            self.notion.update_block(block_id, {"table_row": {"cells": new_cells}})
            print(f"Updated table row {block_id}")
            time.sleep(self.time_between_requests)

    def _copy_and_transform_block(self, block: dict) -> dict:
        """
        Create a copy of the given block with raw KaTeX replaced with Notion equations.
        :param block: The block to transform
        :return: The transformed block
        """
        block = deepcopy(block)  # deep copy to copy all nested block objects
        block_type = block["type"]

        # Handle blocks with rich text
        if block_type in RICH_TEXT_BLOCK_TYPES:
            rich_text_list = block[block_type].get("rich_text", [])

            # Check for block equation
            expression = is_block_equation(rich_text_list)
            if expression:
                print(f"Creating block equation: {expression[:50]}...")
                return {
                    "type": "equation",
                    "equation": {"expression": expression}
                }

            # Convert inline equations
            if rich_text_list:
                _, new_rich = convert_inline_equations(rich_text_list)
                block[block_type]["rich_text"] = new_rich

        # Handle table rows
        if block_type == "table_row":
            cells = block["table_row"]["cells"]
            new_cells = []
            for cell in cells:
                _, new_rich = convert_inline_equations(cell)
                new_cells.append(new_rich)
            block["table_row"]["cells"] = new_cells

        # Recurse into children
        if block.get("has_children"):
            children = []
            for child in self.notion.get_children(block["id"]):
                children.append(self._copy_and_transform_block(child))
            if children:
                block[block_type]["children"] = children

        # Remove old metadata not needed for creation
        for key in ["object", "id", "created_time", "last_edited_time",
                    "created_by", "last_edited_by", "archived", "in_trash",
                    "parent", "has_children"]:
            block.pop(key, None)

        return block

    def _replace_with_block_equation(self, block: dict, expression: str):
        """
        Replace a paragraph block with a block equation.
        Notion API doesn't allow chnaging block types, so we have to delete and replace.

        :param block: Paragraph block to replace
        :param expression: The KaTeX expression without delimiters
        """
        block_id = block["id"]
        parent = block["parent"]
        parent_id = parent.get("page_id") or parent.get("block_id")  # could be page or block

        if not parent_id:
            print(f"Warning: Could not find parent for {block_id}")
            return

        # Create new equation block after the old one
        self.notion.append_block(
            parent_id,
            data={"type": "equation", "equation": {"expression": expression}},
            after=block_id
        )
        time.sleep(self.time_between_requests)

        # Delete the old block
        self.notion.delete_block(block_id)
        print(f"Created block equation: {expression[:50]}...")
        time.sleep(self.time_between_requests)


# --- Utility (No API requests) ---

# Block types that contain "rich_text" arrays
RICH_TEXT_BLOCK_TYPES = {
    "paragraph", "heading_1", "heading_2", "heading_3",
    "bulleted_list_item", "numbered_list_item",
    "to_do", "quote", "callout", "toggle"
}

# Pattern for inline equations
# group(1) is for Notion's inline $$...$$
# group(2) is for standard Markdown's inline $...$
INLINE_PATTERN = re.compile(r'(?<!\\)\$\$(?=\s*\S)(.*?)\$\$|(?<!\\)\$(?=\s*\S)(.*?)\$')

# Pattern for block equations $$...$$ on their own line
BLOCK_PATTERN = re.compile(r'^\$\$(.+?)\$\$$', re.DOTALL)

def convert_inline_equations(rich_text_list: list[dict]) -> tuple[bool, list[dict]]:
    """
    Converts inline $...$ and $$...$$ in "text" spans to equation objects.
    Passes existing "equation" spans and other non-text types through unmodified.

    :param rich_text_list: List of rich text objects from a Notion block
    :return: Tuple of
        - modified: if any equations were converted
        - new_rich_text: the updated list of rich text objects
    """
    new_rich_text = []
    modified = False

    for span in rich_text_list:
        # If not a text span (e.g., an existing equation), leave as is
        if span["type"] != "text":
            new_rich_text.append(span)
            continue

        content = span["text"]["content"]
        ann = span.get("annotations", {})
        pos = 0

        # Find all raw KaTeX matches within this single text span
        for match in INLINE_PATTERN.finditer(content):
            start, end = match.span()

            # 1. Add any text before the match without modification
            if start > pos:
                new_span = {
                    "type": "text",
                    "text": {"content": content[pos:start]}
                }
                if ann:
                    new_span["annotations"] = ann
                new_rich_text.append(new_span)

            # 2. Convert the match into an equation object
            expression_raw = match.group(1) if match.group(1) is not None else match.group(2)
            expression = expression_raw.strip()

            if not expression:
                # Empty match (e.g., "$ $"), add it back as text
                new_span = {
                    "type": "text",
                    "text": {"content": content[start:end]}
                }
                if ann:
                    new_span["annotations"] = ann
                new_rich_text.append(new_span)
            else:
                # Valid equation, create an equation object
                new_equation = {
                    "type": "equation",
                    "equation": {"expression": expression}
                }

                # Only code, color, and background color affect the appearance of equations, but might as well copy all
                if ann:
                    new_equation["annotations"] = ann

                new_rich_text.append(new_equation)
                modified = True

            pos = end

        # 3. Add any remaining text after the last match
        if pos < len(content):
            new_span = {
                "type": "text",
                "text": {"content": content[pos:]}
            }
            if ann:
                new_span["annotations"] = ann
            new_rich_text.append(new_span)

    return modified, new_rich_text


def is_block_equation(rich_text_list: list[dict]) -> str | None:
    """
    Check if the rich text represents a block equation ($$...$$ on its own line).

    :param rich_text_list: List of rich text objects
    :return: The expression string if it's a block equation, None otherwise
    """
    if not rich_text_list:
        return None

    full_text = "".join(
        span.get("text", {}).get("content", "") if span["type"] == "text"
        else span.get("plain_text", "")
        for span in rich_text_list
    ).strip()

    block_match = BLOCK_PATTERN.match(full_text)
    if block_match:
        expression = block_match.group(1).strip()
        return expression if expression else None  # might be empty/all whitespace

    return None
