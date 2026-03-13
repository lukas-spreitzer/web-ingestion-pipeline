import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from .logger import get_logger


def extract_metadata(html: str, url: str, page_id: str, version: int = 1) -> Dict[str, Any]:
    logger = get_logger()
    logger.info(f"Extracting metadata for {url}")

    try:
        soup = BeautifulSoup(html, 'lxml')

        # Extract title (prefer <title> tag, fallback to first <h1>)
        title = None
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        elif soup.h1:
            title = soup.h1.get_text().strip()
        else:
            title = url  # fallback to URL

        # Extract og:image for thumbnail
        og_image = None
        og_image_tag = soup.find('meta', property='og:image')
        if og_image_tag and og_image_tag.get('content'):
            og_image = og_image_tag['content'].strip()

        # Compute SHA1 hash of raw HTML
        source_hash = hashlib.sha1(html.encode('utf-8')).hexdigest()

        # Get current timestamp
        date_scraped = datetime.now().isoformat()

        metadata = {
            'id': page_id,
            'url': url,
            'title': title,
            'og_image': og_image,
            'date_scraped': date_scraped,
            'version': version,
            'source_hash': source_hash
        }

        logger.info(f"Extracted metadata: {metadata['title']}, og_image: {og_image}, hash: {source_hash[:8]}...")
        return metadata

    except Exception as e:
        logger.error(f"Error extracting metadata: {str(e)}")
        raise


def create_pdf_metadata(file_path_or_url: str, page_id: str, pdf_text: str, source_hash: str, is_url: bool, version: int = 1) -> Dict[str, Any]:
    """
    Create metadata for a PDF file. Does NOT extract metadata from PDF itself.
    
    Args:
        file_path_or_url: Either a URL or local file path
        page_id: UUID for this PDF
        pdf_text: Extracted text from PDF
        source_hash: SHA1 hash of PDF content
        is_url: True if file_path_or_url is a URL, False if local file
        version: Version number (default: 1)
    
    Returns:
        Dict with metadata similar to web pages
    """
    logger = get_logger()
    logger.info(f"Creating metadata for PDF: {file_path_or_url}")
    
    try:
        # Determine title from filename or URL basename
        if is_url:
            parsed_url = urlparse(file_path_or_url)
            title = Path(parsed_url.path).stem or parsed_url.path
            if not title or title == '/':
                title = file_path_or_url
        else:
            title = Path(file_path_or_url).stem
        
        # Get current timestamp
        date_scraped = datetime.now().isoformat()
        
        metadata = {
            'id': page_id,
            'url': file_path_or_url if is_url else None,
            'file_path': file_path_or_url if not is_url else None,
            'title': title,
            'date_scraped': date_scraped,
            'version': version,
            'source_hash': source_hash,
            'content_type': 'pdf'
        }
        
        logger.info(f"Created metadata: {metadata['title']}, hash: {source_hash[:8]}...")
        return metadata
        
    except Exception as e:
        logger.error(f"Error creating PDF metadata: {str(e)}")
        raise
