from notion_client import Client
import re

class NotionAPI:
    def __init__(self, secret: str):
        self.client = Client(auth=secret)

    def get_page(self, page_id):
        return self.client.pages.retrieve(page_id=page_id)

    def update_block(self, block_id, data):
        return self.client.blocks.update(block_id=block_id, **data)

    def append_block(self, parent_id, data, after=None):
        return self.client.blocks.children.append(parent_id, children=data, after=after)

    def delete_block(self, block_id):
        return self.client.blocks.delete(block_id=block_id)

    @staticmethod
    def extract_page_id(input_str):
        """
        Extracts and normalizes a Notion page ID from a URL or plain ID.

        Supports inputs like:
            - https://www.notion.so/Example-Page-Title-1-380c78c0e0f54565bdbdc4ccb079050d?source=copy_link
            - 380c78c0-e0f5-4565-bdbd-c4ccb079050d
            - 380c78c0e0f54565bdbdc4ccb079050d

        Returns:
            Normalized ID: 380c78c0-e0f5-4565-bdbd-c4ccb079050d
            or None if no valid ID found.
        """

        clean_input = input_str.replace("-", "").lower()
        match = re.match(PAGE_ID_PATTERN, clean_input)
        if not match:
            return None
        raw_id = match.group(0)

        # Notion ID hyphen pattern: 8-4-4-4-12
        return f"{raw_id[0:8]}-{raw_id[8:12]}-{raw_id[12:16]}-{raw_id[16:20]}-{raw_id[20:32]}"