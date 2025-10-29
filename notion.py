from notion_client import Client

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
