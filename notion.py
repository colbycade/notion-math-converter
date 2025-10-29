from notion_client import Client, helpers

class NotionClient:
    """Wrapper around the Notion API client"""
    PAGE_SIZE = 100  # Use Notion API pagination size limit

    def __init__(self, secret: str):
        self.client = Client(auth=secret)

    def get_page(self, page_id: str) -> dict[str, any]:
        """
        Retrieve a Notion page object
        (https://developers.notion.com/reference/page).
        """
        return self.client.pages.retrieve(page_id=page_id)

    def get_page_title(self, page_id: str) -> str:
        """
        Retrieve the title of a Notion page.
        :param page_id: ID of the page to retrieve
        :return: The title of the page, or "Untitled" if not found

        Expected page properties structure:
        "properties": {
            "Title": {
              "type": "title",
              "title": [{ "plain_text": "Example Page Title" }]
            }
        }
        """
        page = self.client.pages.retrieve(page_id=page_id)
        for prop in page.get("properties", {}).values():
            if prop.get("type") == "title":
                title_items = prop.get("title", [])
                if title_items:
                    return "".join(t.get("plain_text", "") for t in title_items).strip()
        return "Untitled"

    def get_children(self, block_id: str) -> list[dict[str, any]]:
        """
        Lazily fetch all children of a page or other block object
        (https://developers.notion.com/reference/block)
        """

        all_children = []
        start_cursor = None
        while True:
            resp = self.client.blocks.children.list(
                block_id=block_id,
                start_cursor=start_cursor,
                page_size=self.PAGE_SIZE
            )
            all_children.extend(resp.get("results", []))
            if not resp.get("has_more"):
                break
            start_cursor = resp.get("next_cursor")
        return all_children

    def create_page(self, parent_id: str, title: str, children: list[dict[str, any]] = None) -> dict[str, any]:
        """
        Create a new Notion page under a specified parent.
        (https://developers.notion.com/reference/post-page)
        :param parent_id: ID of the parent page.
        :param title: Title of the new page.
        :param children: Optional list of block objects to append as content.
        :return: The created page object.
        """
        return self.client.pages.create(
            parent={"type": "page_id", "page_id": parent_id},
            properties={"title": [{"type": "text", "text": {"content": title}}]},
            children=children or []
        )

    def update_block(self, block_id, data):
        """
        Update the properties of a block.
        (https://developers.notion.com/reference/update-a-block).
        :param block_id: ID of the block to update
        :param data: A dictionary of properties to update
        :return: The updated block object
        """
        return self.client.blocks.update(block_id=block_id, **data)

    def delete_block(self, block_id: str) -> dict[str, any]:
        """
        Delete (archive) a block.
        (https://developers.notion.com/reference/delete-a-block).
        :param block_id: ID of the block to delete
        :return: The deleted block object
        """
        return self.client.blocks.delete(block_id=block_id)

    def append_block(self, parent_id: str, data: dict[str, any], after=None) -> dict[str, any]:
        """
        Create and append a single block to a parent block.
        (https://developers.notion.com/reference/patch-block-children)
        :param parent_id: ID of the parent block or page
        :param data: The block object to append
        :param after: ID of the block to append after, else appends to end
        :return: List of top-level appended blocks
        """
        return self.client.blocks.children.append(
            parent_id,
            children=[data],
            after=after
        )

    @staticmethod
    def extract_page_id(page_url: str) -> str:
        return helpers.extract_page_id(page_url)
