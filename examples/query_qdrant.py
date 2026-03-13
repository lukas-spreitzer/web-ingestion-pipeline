#!/usr/bin/env python3
"""
Example script showing how to query the Qdrant vector database.
"""

import os
from openai import OpenAI
from qdrant_client import QdrantClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def generate_query_embedding(query_text: str) -> list:
    """Generate an embedding for the query text."""
    client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

    response = client.embeddings.create(
        input=query_text,
        model="text-embedding-3-small"
    )

    return response.data[0].embedding


def search_similar_content(query: str, limit: int = 5):
    """Search for similar content in Qdrant."""

    # Connect to Qdrant
    qdrant = QdrantClient(
        url="https://28aaf643-9b0e-4799-b940-1b67ad6c14de.us-west-2-0.aws.cloud.qdrant.io",
        api_key=os.getenv('QDRANT_API_KEY')
    )

    # Generate query embedding
    print(f"Generating embedding for query: '{query}'")
    query_embedding = generate_query_embedding(query)

    # Search for similar vectors
    print(f"\nSearching for {limit} most similar chunks...")
    results = qdrant.search(
        collection_name="faq-agb",
        query_vector=query_embedding,
        limit=limit
    )

    # Display results
    print("\n" + "="*60)
    print("SEARCH RESULTS")
    print("="*60)

    for i, result in enumerate(results, 1):
        print(f"\n{i}. Score: {result.score:.4f}")
        print(f"   URL: {result.payload.get('url', 'N/A')}")
        print(f"   Chunk: {result.payload.get('chunk_number', 'N/A')}")
        print(f"   Content preview:")
        content = result.payload.get('content', '')
        preview = content[:200] + "..." if len(content) > 200 else content
        print(f"   {preview}")

    return results


def list_collections():
    """List all collections in Qdrant."""
    qdrant = QdrantClient(
        url="https://28aaf643-9b0e-4799-b940-1b67ad6c14de.us-west-2-0.aws.cloud.qdrant.io",
        api_key=os.getenv('QDRANT_API_KEY')
    )
    collections = qdrant.get_collections()

    print("Available collections:")
    for collection in collections.collections:
        info = qdrant.get_collection(collection.name)
        print(f"  - {collection.name}: {info.vectors_count} vectors")


def main():
    print("="*60)
    print("Qdrant Query Example")
    print("="*60)

    # List collections
    list_collections()

    # Example queries
    queries = [
        "What are vector databases?",
        "How do embeddings work?",
        "Machine learning applications"
    ]

    print("\n" + "="*60)
    print("Example Queries")
    print("="*60)

    for query in queries:
        print(f"\nQuery: '{query}'")
        try:
            results = search_similar_content(query, limit=3)
            print(f"Found {len(results)} results")
        except Exception as e:
            print(f"Error: {e}")

        print("\n" + "-"*60)


if __name__ == '__main__':
    main()
