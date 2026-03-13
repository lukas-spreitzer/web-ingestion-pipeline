import os
from typing import List, Dict, Any
from meilisearch import Client
from .config_loader import config
from .logger import get_logger


class MeiliIndexer:
    def __init__(self):
        self.logger = get_logger()
        meili_url = config.get('meilisearch_url', 'http://localhost:7700')
        meili_api_key = os.getenv('MEILISEARCH_API_KEY')
        self.index_name = config.get('meilisearch_index', 'westbahn-knowledge')
        self.client = Client(meili_url, meili_api_key)
        self._ensure_index()

    def _ensure_index(self):
        try:
            self.client.get_index(self.index_name)
            self.logger.info(f"Meilisearch index '{self.index_name}' already exists")
        except Exception:
            self.logger.info(f"Creating Meilisearch index '{self.index_name}'")
            task = self.client.create_index(self.index_name, {'primaryKey': 'id'})
            self.client.wait_for_task(task.task_uid)

        index = self.client.index(self.index_name)
        index.update_searchable_attributes(['content', 'title', 'url'])
        index.update_filterable_attributes(['page_id', 'url', 'og_image', 'source_hash'])
        index.update_displayed_attributes([
            'id', 'page_id', 'chunk_number', 'url', 'title', 'og_image',
            'content', 'source_file', 'source_hash'
        ])

    def _hash_exists(self, index, source_hash: str) -> bool:
        """Returns True if any chunk with this source_hash is already indexed."""
        result = index.search('', {
            'filter': f'source_hash = "{source_hash}"',
            'limit': 1,
            'attributesToRetrieve': ['id']
        })
        return result['estimatedTotalHits'] > 0

    def _delete_chunks_by_url(self, index, url: str):
        """Delete all chunks for a given URL (stale content after a page update)."""
        self.logger.info(f"Deleting stale chunks for URL: {url}")
        task = index.delete_documents_by_filter(f'url = "{url}"')
        self.client.wait_for_task(task.task_uid)

    def index_chunks(self, chunks: List[Dict[str, Any]]) -> bool:
        if not chunks:
            self.logger.info("No chunks to index in Meilisearch, skipping")
            return True

        source_hash = chunks[0]['metadata'].get('source_hash')
        url = chunks[0]['metadata'].get('url')
        index = self.client.index(self.index_name)

        # Dedup: same hash already indexed → skip
        if source_hash and self._hash_exists(index, source_hash):
            self.logger.info(f"Skipping Meilisearch indexing — source_hash {source_hash[:8]}... already exists")
            return True

        # Content changed: delete stale chunks for this URL before inserting new ones
        if url:
            self._delete_chunks_by_url(index, url)

        self.logger.info(f"Indexing {len(chunks)} chunks into Meilisearch")

        try:
            documents = []
            for chunk in chunks:
                doc = {
                    'id': f"{chunk['metadata']['id']}_{chunk['number']}",
                    'page_id': chunk['metadata']['id'],
                    'chunk_number': chunk['number'],
                    'url': chunk['metadata'].get('url'),
                    'title': chunk['metadata'].get('title'),
                    'og_image': chunk['metadata'].get('og_image'),
                    'source_hash': chunk['metadata'].get('source_hash'),
                    'source_file': chunk['metadata']['source_file'],
                    'content': chunk['content'],
                }
                documents.append({k: v for k, v in doc.items() if v is not None})

            task = index.add_documents(documents)
            self.client.wait_for_task(task.task_uid)

            self.logger.info(f"Successfully indexed {len(documents)} chunks into Meilisearch")
            return True

        except Exception as e:
            self.logger.error(f"Error indexing into Meilisearch: {str(e)}")
            raise


def index_chunks(chunks: List[Dict[str, Any]]) -> bool:
    indexer = MeiliIndexer()
    return indexer.index_chunks(chunks)
