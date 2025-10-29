from copy import deepcopy
from notion import NotionClient

class PageRenderer:
    """Performs KaTeX rendering on a Notion page either in-place or in a copy."""

    def __init__(self, notion: NotionClient, page_id: str, time_between_requests: float = 0.33):
        self.notion = notion
        self.page_id = page_id
        self.time_between_requests = time_between_requests
        self.page_object = self.notion.get_page(page_id)
        self.page_title = self.notion.get_page_title(page_id)

    def render_inplace(self):
        """
        Render KaTeX in place on the page.
        - Only updates blocks that contain unrendered KaTeX.
        - Requires separate API call for each block, so speed is limited by Notion's rate limit of ~3 requests per second.
        """
        print(f"Processing page in-place: {page_id}")

        # Process each top-level block in the page
        for block in self.notion.get_children(self.page_id):
            self._process_block_inplace(block)

    def render_copy(self, parent_id, copy_title=None):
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
            block_copy = deepcopy(block)  # deep copy to copy all nested block objects
            transformed_block = _proccess_block_copy(block_copy)
            transformed_blocks.append(transformed_block)
        print(f"Transformed {len(transformed_blocks)} top-level blocks")

        # Create a new page with the transformed blocks as its content
        new_page = self.notion.create_page(parent_id, copy_title, transformed_blocks)
        print(f"Created new page: https://notion.so/{new_page['id'].replace('-', '')}")

    def _process_block_inplace(self, block) -> None:
        """
        Recursively convert raw KaTeX into Notion equations in place in the given block.
        """
        pass

    def _process_block_copy(self, block):
        """
        Recursively convert raw KaTeX into Notion equations in the given block.
        """
        pass
