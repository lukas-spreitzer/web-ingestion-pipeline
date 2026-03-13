import os
import uuid
from pathlib import Path
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from .config_loader import config
from .logger import get_logger
from .fetch import fetch_html
from .normalize import normalize_html_to_markdown, pdf_text_to_markdown
from .metadata import extract_metadata, create_pdf_metadata
from .markdown_writer import write_markdown_file
from .chunker import chunk_markdown
from .embedder import embed_and_insert
from .meili_indexer import index_chunks as meili_index_chunks
from .pdf_processor import process_pdf


class Pipeline:
    def __init__(self):
        self.logger = get_logger()
        self.processed_hashes = set()

        # Initialize Qdrant client for deduplication checks
        qdrant_url = config.get('qdrant_url', 'http://localhost:6333')
        qdrant_api_key = os.getenv('QDRANT_API_KEY')
        self.collection_name = config.get('collection_name', 'faq-agb')
        self.qdrant = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)

    def _check_duplicate(self, source_hash: str) -> bool:
        if source_hash in self.processed_hashes:
            return True

        try:
            # Search Qdrant for existing pages with this hash
            results = self.qdrant.scroll(
                collection_name=self.collection_name,
                scroll_filter={
                    "must": [
                        {
                            "key": "page_id",
                            "match": {"value": source_hash}
                        }
                    ]
                },
                limit=1
            )

            if results and len(results[0]) > 0:
                return True

        except Exception as e:
            self.logger.warning(f"Error checking for duplicates: {str(e)}")

        return False

    def _is_pdf_url(self, url: str) -> bool:
        """Check if URL points to a PDF."""
        url_lower = url.lower()
        return url_lower.endswith('.pdf') or 'application/pdf' in url_lower

    def _is_pdf_file(self, file_path: str) -> bool:
        """Check if local file is a PDF."""
        path = Path(file_path)
        return path.exists() and path.suffix.lower() == '.pdf'

    def process_page(self, html: str, url: str, page_id: str, crawl4ai_markdown: str = None) -> Dict[str, Any]:
        """Process a single page (used for both single and deep crawl)."""
        try:
            # Step 1: Extract metadata
            metadata = extract_metadata(html, url, page_id)

            # Step 2: Check for duplicates
            if self._check_duplicate(metadata['source_hash']):
                self.logger.info(f"Skipping duplicate page (hash: {metadata['source_hash'][:8]}...)")
                return {
                    'status': 'skipped',
                    'reason': 'duplicate',
                    'url': url,
                    'hash': metadata['source_hash']
                }

            # Step 3: Normalize HTML to Markdown
            # Use Crawl4AI's markdown if available (much better for FAQs, tabs, accordions!)
            markdown = normalize_html_to_markdown(html, crawl4ai_markdown=crawl4ai_markdown)

            # Step 4: Write Markdown file
            md_filepath = write_markdown_file(metadata, markdown)

            # Step 5: Chunk Markdown
            chunks = chunk_markdown(md_filepath)

            # Step 6: Embed and insert into Qdrant + index into Meilisearch
            if len(chunks) > 0:
                embed_and_insert(chunks)
                meili_index_chunks(chunks)
            else:
                self.logger.warning(f"No chunks created for {url} - page may be empty or have no extractable content")

            # Mark hash as processed
            self.processed_hashes.add(metadata['source_hash'])

            self.logger.info(f"Successfully processed {url} ({len(chunks)} chunks)")

            return {
                'status': 'success',
                'url': url,
                'page_id': page_id,
                'title': metadata['title'],
                'chunks': len(chunks),
                'hash': metadata['source_hash']
            }

        except Exception as e:
            self.logger.error(f"Error processing {url}: {str(e)}")
            return {
                'status': 'failed',
                'url': url,
                'error': str(e)
            }

    def process_url(self, url: str, deep_crawl: bool = False, max_depth: int = 2) -> List[Dict[str, Any]]:
        """
        Process a URL. If deep_crawl is True, crawls the entire site.
        
        Returns:
            List of results (one per page discovered)
        """
        self.logger.info(f"Processing URL: {url} (deep_crawl={deep_crawl})")

        try:
            # Step 1: Fetch HTML (may return multiple pages if deep_crawl=True)
            pages = fetch_html(url, deep_crawl=deep_crawl, max_depth=max_depth)
            
            if not pages:
                return [{
                    'status': 'failed',
                    'url': url,
                    'error': 'No pages fetched'
                }]

            # Step 2: Process each page
            results = []
            for page in pages:
                result = self.process_page(
                    html=page['html'],
                    url=page['url'],
                    page_id=page['page_id'],
                    crawl4ai_markdown=page.get('markdown')  # Pass Crawl4AI markdown!
                )
                results.append(result)

            return results

        except Exception as e:
            self.logger.error(f"Error processing {url}: {str(e)}")
            return [{
                'status': 'failed',
                'url': url,
                'error': str(e)
            }]

    def process_pdf(self, pdf_path_or_url: str, is_url: bool) -> Dict[str, Any]:
        """
        Process a PDF file (from URL or local path).
        
        Args:
            pdf_path_or_url: Either a URL or local file path
            is_url: True if pdf_path_or_url is a URL, False if local file
        
        Returns:
            Dict with processing result
        """
        self.logger.info(f"Processing PDF: {pdf_path_or_url} (is_url={is_url})")
        
        try:
            # Step 1: Extract text from PDF
            pdf_data = process_pdf(pdf_path_or_url, is_url)
            pdf_text = pdf_data['text']
            source_hash = pdf_data['source_hash']
            
            # Step 2: Generate page ID
            page_id = str(uuid.uuid4())
            
            # Step 3: Create metadata
            metadata = create_pdf_metadata(
                file_path_or_url=pdf_path_or_url,
                page_id=page_id,
                pdf_text=pdf_text,
                source_hash=source_hash,
                is_url=is_url
            )
            
            # Step 4: Check for duplicates
            if self._check_duplicate(metadata['source_hash']):
                self.logger.info(f"Skipping duplicate PDF (hash: {metadata['source_hash'][:8]}...)")
                return {
                    'status': 'skipped',
                    'reason': 'duplicate',
                    'url': pdf_path_or_url if is_url else None,
                    'file_path': pdf_path_or_url if not is_url else None,
                    'hash': metadata['source_hash']
                }
            
            # Step 5: Convert PDF text to Markdown
            markdown = pdf_text_to_markdown(pdf_text)
            
            # Step 6: Write Markdown file
            md_filepath = write_markdown_file(metadata, markdown)
            
            # Step 7: Chunk Markdown
            chunks = chunk_markdown(md_filepath)
            
            # Step 8: Embed and insert into Qdrant + index into Meilisearch
            if len(chunks) > 0:
                embed_and_insert(chunks)
                meili_index_chunks(chunks)
            else:
                self.logger.warning(f"No chunks created for PDF {pdf_path_or_url} - PDF may be empty or have no extractable content")
            
            # Mark hash as processed
            self.processed_hashes.add(metadata['source_hash'])
            
            self.logger.info(f"Successfully processed PDF {pdf_path_or_url} ({len(chunks)} chunks)")
            
            return {
                'status': 'success',
                'url': pdf_path_or_url if is_url else None,
                'file_path': pdf_path_or_url if not is_url else None,
                'page_id': page_id,
                'title': metadata['title'],
                'chunks': len(chunks),
                'hash': metadata['source_hash']
            }
            
        except Exception as e:
            self.logger.error(f"Error processing PDF {pdf_path_or_url}: {str(e)}")
            return {
                'status': 'failed',
                'url': pdf_path_or_url if is_url else None,
                'file_path': pdf_path_or_url if not is_url else None,
                'error': str(e)
            }

    def run(self, url_list: List[str] = None, pdf_list: List[str] = None, deep_crawl: bool = False, max_depth: int = 2) -> List[Dict[str, Any]]:
        """
        Run the pipeline on a list of URLs and/or PDFs.
        
        Args:
            url_list: List of URLs to process (can include PDF URLs)
            pdf_list: List of local PDF file paths to process
            deep_crawl: If True, crawl entire sites following links
            max_depth: Maximum crawl depth (only used if deep_crawl=True)
        """
        url_list = url_list or []
        pdf_list = pdf_list or []
        
        self.logger.info(f"Starting pipeline for {len(url_list)} URLs and {len(pdf_list)} PDFs (deep_crawl={deep_crawl})")
        all_results = []

        # Process URLs (detect PDFs automatically)
        for url in url_list:
            if self._is_pdf_url(url):
                # Process as PDF
                result = self.process_pdf(url, is_url=True)
                all_results.append(result)
            else:
                # Process as web page
                page_results = self.process_url(url, deep_crawl=deep_crawl, max_depth=max_depth)
                all_results.extend(page_results)

        # Process local PDF files
        for pdf_path in pdf_list:
            if self._is_pdf_file(pdf_path):
                result = self.process_pdf(pdf_path, is_url=False)
                all_results.append(result)
            else:
                self.logger.warning(f"Skipping invalid PDF file: {pdf_path}")
                all_results.append({
                    'status': 'failed',
                    'file_path': pdf_path,
                    'error': 'File does not exist or is not a PDF'
                })

        # Summary
        success_count = sum(1 for r in all_results if r['status'] == 'success')
        skipped_count = sum(1 for r in all_results if r['status'] == 'skipped')
        failed_count = sum(1 for r in all_results if r['status'] == 'failed')

        self.logger.info(f"Pipeline complete: {success_count} successful, {skipped_count} skipped, {failed_count} failed")
        self.logger.info(f"Total items processed: {len(all_results)}")

        return all_results


def run_pipeline(url_list: List[str] = None, pdf_list: List[str] = None, deep_crawl: bool = False, max_depth: int = 2) -> List[Dict[str, Any]]:
    pipeline = Pipeline()
    return pipeline.run(url_list=url_list, pdf_list=pdf_list, deep_crawl=deep_crawl, max_depth=max_depth)
