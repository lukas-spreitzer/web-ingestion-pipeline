#!/usr/bin/env python3
"""
Interactive Query Tool for Qdrant Vector Database

Query your ingested content and evaluate embedding quality with example queries
in German and English.

Usage:
    python query_embeddings.py                    # Interactive mode
    python query_embeddings.py --query "question" # Single query
    python query_embeddings.py --test             # Run test queries
"""

import argparse
import os
import sys
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, Distance, VectorParams, Filter, FieldCondition, MatchValue

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config_loader import config
from src.logger import get_logger


class EmbeddingQueryTool:
    def __init__(self):
        """Initialize the query tool."""
        config.load()
        self.logger = get_logger()

        # Initialize OpenAI client
        api_key = config.get('openai_api_key') or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OpenAI API key not found in config or OPENAI_API_KEY environment variable")
        self.openai_client = OpenAI(api_key=api_key)

        # Initialize Qdrant client
        qdrant_url = config.get('qdrant_url', 'http://localhost:6333')
        qdrant_api_key = os.getenv('QDRANT_API_KEY')
        self.collection_name = config.get('collection_name', 'faq-agb')
        self.qdrant = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)

        # Get embedding config
        self.embedding_model = config.get('embedding_model', 'text-embedding-3-small')
        self.embedding_dimensions = config.get('embedding_dimensions', 1536)

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a text query."""
        response = self.openai_client.embeddings.create(
            input=text,
            model=self.embedding_model
        )
        return response.data[0].embedding

    def search(self, query: str, limit: int = 5, filter_url: str = None) -> List[Dict[str, Any]]:
        """
        Search for similar content in Qdrant.

        Args:
            query: Search query text
            limit: Number of results to return
            filter_url: Optional URL filter (e.g., only search in specific domain)

        Returns:
            List of search results with metadata
        """
        # Generate embedding for query
        query_vector = self.generate_embedding(query)

        # Build filter if provided
        query_filter = None
        if filter_url:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="url",
                        match=MatchValue(value=filter_url)
                    )
                ]
            )

        # Search in Qdrant
        response = self.qdrant.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=True,
            query_filter=query_filter
        )
        results = response.points

        # Format results
        formatted_results = []
        for result in results:
            # Extract title from URL if not in payload
            url = result.payload.get('url', '')
            title = result.payload.get('title', '')
            if not title and url:
                # Extract filename or path from URL as title
                title = url.split('/')[-1] or url

            formatted_results.append({
                'score': result.score,
                'url': url,
                'title': title,
                'text': result.payload.get('content', ''),  # Use 'content' not 'text'
                'page_id': result.payload.get('page_id', ''),
                'chunk_id': result.payload.get('chunk_number', '')  # Use 'chunk_number'
            })

        return formatted_results

    def print_results(self, query: str, results: List[Dict[str, Any]], show_full_text: bool = False):
        """Pretty print search results."""
        print("\n" + "=" * 80)
        print(f"Query: {query}")
        print("=" * 80)

        if not results:
            print("No results found.")
            return

        for i, result in enumerate(results, 1):
            score = result['score']
            url = result['url']
            title = result['title']
            text = result['text']

            # Determine score color/emoji
            if score >= 0.8:
                score_indicator = "🟢 EXCELLENT"
            elif score >= 0.7:
                score_indicator = "🟡 GOOD"
            elif score >= 0.6:
                score_indicator = "🟠 FAIR"
            else:
                score_indicator = "🔴 WEAK"

            print(f"\n{i}. {score_indicator} (Score: {score:.4f})")
            print(f"   Title: {title}")
            print(f"   URL: {url}")

            # Show text snippet or full text
            if show_full_text:
                print(f"   Text:\n   {text}")
            else:
                snippet = text[:200] + "..." if len(text) > 200 else text
                print(f"   Snippet: {snippet}")

        print("\n" + "=" * 80)

    def evaluate_query(self, query: str, expected_keywords: List[str] = None, limit: int = 5):
        """
        Evaluate a query and provide quality assessment.

        Args:
            query: Search query
            expected_keywords: Keywords that should appear in results
            limit: Number of results
        """
        results = self.search(query, limit=limit)

        print("\n" + "=" * 80)
        print(f"EVALUATION: {query}")
        print("=" * 80)

        if not results:
            print("❌ No results found - this is a problem!")
            return

        # Calculate metrics
        avg_score = sum(r['score'] for r in results) / len(results)
        max_score = results[0]['score']
        min_score = results[-1]['score']

        print(f"\n📊 Score Metrics:")
        print(f"   Average Score: {avg_score:.4f}")
        print(f"   Best Score: {max_score:.4f}")
        print(f"   Worst Score: {min_score:.4f}")

        # Evaluate expected keywords if provided
        if expected_keywords:
            print(f"\n🔍 Keyword Analysis:")
            for keyword in expected_keywords:
                keyword_lower = keyword.lower()
                found_in = []
                for i, result in enumerate(results, 1):
                    text_lower = result['text'].lower()
                    title_lower = result['title'].lower()
                    if keyword_lower in text_lower or keyword_lower in title_lower:
                        found_in.append(i)

                if found_in:
                    print(f"   ✅ '{keyword}' found in results: {found_in}")
                else:
                    print(f"   ❌ '{keyword}' NOT found in any result")

        # Quality assessment
        print(f"\n💡 Quality Assessment:")
        if max_score >= 0.8:
            print("   ✅ Excellent top result - very relevant match")
        elif max_score >= 0.7:
            print("   🟡 Good top result - relevant but not perfect")
        elif max_score >= 0.6:
            print("   🟠 Fair top result - may need query refinement")
        else:
            print("   ❌ Weak top result - query or content may need improvement")

        if avg_score >= 0.7:
            print("   ✅ Overall results are strong")
        elif avg_score >= 0.6:
            print("   🟡 Overall results are acceptable")
        else:
            print("   🟠 Overall results are weak - consider refining")

        # Show results
        self.print_results(query, results)

    def run_test_queries(self):
        """Run a set of test queries in German and English."""
        print("\n" + "=" * 80)
        print("RUNNING TEST QUERIES")
        print("=" * 80)

        test_queries = {
            "German Queries": [
                {
                    "query": "Welche Rechte habe ich bei Verspätung?",
                    "keywords": ["verspätung", "rechte", "entschädigung"],
                    "description": "Passenger rights query in German"
                },
                {
                    "query": "Wie kann ich ein Ticket kaufen?",
                    "keywords": ["ticket", "kaufen", "buchen"],
                    "description": "Ticket purchase query in German"
                },
                {
                    "query": "Fahrrad mitnehmen Westbahn",
                    "keywords": ["fahrrad", "mitnahme", "fahrradstellplatz"],
                    "description": "Bicycle transport query in German"
                },
                {
                    "query": "Klimaticket Österreich gültig",
                    "keywords": ["klimaticket", "gültig", "österreich"],
                    "description": "Climate ticket validity in German"
                }
            ],
            "English Queries": [
                {
                    "query": "What are my rights if the train is delayed?",
                    "keywords": ["delay", "rights", "compensation"],
                    "description": "Passenger rights query in English"
                },
                {
                    "query": "How do I buy a ticket?",
                    "keywords": ["ticket", "buy", "purchase"],
                    "description": "Ticket purchase query in English"
                },
                {
                    "query": "Can I bring my bicycle on the train?",
                    "keywords": ["bicycle", "bike", "transport"],
                    "description": "Bicycle transport query in English"
                },
                {
                    "query": "Climate ticket Austria validity",
                    "keywords": ["climate", "ticket", "valid"],
                    "description": "Climate ticket query in English"
                }
            ]
        }

        for category, queries in test_queries.items():
            print(f"\n{'=' * 80}")
            print(f"{category}")
            print(f"{'=' * 80}")

            for test_case in queries:
                query = test_case['query']
                keywords = test_case['keywords']
                description = test_case['description']

                print(f"\n📝 {description}")
                self.evaluate_query(query, keywords, limit=3)

                input("\nPress Enter to continue to next query...")

    def interactive_mode(self):
        """Run in interactive query mode."""
        print("\n" + "=" * 80)
        print("INTERACTIVE QUERY MODE")
        print("=" * 80)
        print("\nEnter your queries to search the vector database.")
        print("Type 'quit' or 'exit' to stop.")
        print("Type 'test' to run test queries.")
        print("=" * 80 + "\n")

        while True:
            try:
                query = input("Query: ").strip()

                if not query:
                    continue

                if query.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break

                if query.lower() == 'test':
                    self.run_test_queries()
                    continue

                # Perform search
                results = self.search(query, limit=5)
                self.print_results(query, results)

            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
                self.logger.error(f"Query error: {e}", exc_info=True)

    def get_collection_stats(self):
        """Get statistics about the collection."""
        try:
            collection_info = self.qdrant.get_collection(self.collection_name)
            count = collection_info.points_count

            print("\n" + "=" * 80)
            print("COLLECTION STATISTICS")
            print("=" * 80)
            print(f"Collection: {self.collection_name}")
            print(f"Total chunks: {count}")
            print(f"Embedding model: {self.embedding_model}")
            print(f"Embedding dimensions: {self.embedding_dimensions}")
            print("=" * 80 + "\n")

        except Exception as e:
            print(f"❌ Error getting collection stats: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Query and evaluate embeddings in Qdrant vector database"
    )
    parser.add_argument(
        '--query', '-q',
        help='Single query to run'
    )
    parser.add_argument(
        '--test', '-t',
        action='store_true',
        help='Run test queries in German and English'
    )
    parser.add_argument(
        '--limit', '-l',
        type=int,
        default=5,
        help='Number of results to return (default: 5)'
    )
    parser.add_argument(
        '--full-text', '-f',
        action='store_true',
        help='Show full text of results instead of snippets'
    )

    args = parser.parse_args()

    # Load environment variables from .env file
    load_dotenv()

    try:
        # Initialize query tool
        tool = EmbeddingQueryTool()

        # Show collection stats
        tool.get_collection_stats()

        # Run based on arguments
        if args.test:
            # Run test queries
            tool.run_test_queries()
        elif args.query:
            # Single query mode
            results = tool.search(args.query, limit=args.limit)
            tool.print_results(args.query, results, show_full_text=args.full_text)
        else:
            # Interactive mode
            tool.interactive_mode()

        return 0

    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
