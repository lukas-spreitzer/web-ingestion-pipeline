import os
import uuid
from typing import List, Dict, Any
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from .config_loader import config
from .logger import get_logger


class Embedder:
    def __init__(self):
        self.logger = get_logger()
        self.provider = config.get('embedding_provider', 'openai')
        self.model = config.get('embedding_model', 'text-embedding-3-small')
        self.dimension = config.get('embedding_dimension', 1536)

        # Initialize OpenAI client
        if self.provider == 'openai':
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable not set")
            self.client = OpenAI(api_key=api_key)

        # Initialize Qdrant client
        qdrant_url = config.get('qdrant_url', 'http://localhost:6333')
        qdrant_api_key = os.getenv('QDRANT_API_KEY')
        self.qdrant = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
        self.collection_name = config.get('collection_name', 'faq-agb')

        # Ensure collection exists
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            self.qdrant.get_collection(self.collection_name)
            self.logger.info(f"Collection '{self.collection_name}' already exists")
        except:
            self.logger.info(f"Creating collection '{self.collection_name}'")
            self.qdrant.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.dimension,
                    distance=Distance.COSINE
                )
            )

    def generate_embedding(self, text: str) -> List[float]:
        try:
            if self.provider == 'openai':
                response = self.client.embeddings.create(
                    input=text,
                    model=self.model
                )
                return response.data[0].embedding
            else:
                raise ValueError(f"Unsupported embedding provider: {self.provider}")
        except Exception as e:
            self.logger.error(f"Error generating embedding: {str(e)}")
            raise

    def embed_and_insert(self, chunks: List[Dict[str, Any]]) -> bool:
        self.logger.info(f"Embedding and inserting {len(chunks)} chunks")

        # Skip if no chunks to insert
        if not chunks or len(chunks) == 0:
            self.logger.info("No chunks to insert, skipping Qdrant insertion")
            return True

        try:
            points = []

            for chunk in chunks:
                # Generate embedding
                embedding = self.generate_embedding(chunk['content'])

                # Create unique UUID for this chunk (Qdrant requires UUID or integer, not string with underscore)
                chunk_id = str(uuid.uuid4())

                # Create point for Qdrant
                payload = {
                    'page_id': chunk['metadata']['id'],
                    'url': chunk['metadata']['url'],
                    'title': chunk['metadata'].get('title'),
                    'og_image': chunk['metadata'].get('og_image'),
                    'chunk_number': chunk['number'],
                    'source_file': chunk['metadata']['source_file'],
                    'content': chunk['content']
                }
                point = PointStruct(
                    id=chunk_id,
                    vector=embedding,
                    payload={k: v for k, v in payload.items() if v is not None}
                )
                points.append(point)

            # Batch insert into Qdrant
            self.qdrant.upsert(
                collection_name=self.collection_name,
                points=points
            )

            self.logger.info(f"Successfully inserted {len(points)} points into Qdrant")
            return True

        except Exception as e:
            self.logger.error(f"Error inserting into Qdrant: {str(e)}")
            raise


def embed_and_insert(chunks: List[Dict[str, Any]]) -> bool:
    embedder = Embedder()
    return embedder.embed_and_insert(chunks)
