import re
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from readability import Document
from .logger import get_logger


def _remove_navigation_footer(markdown: str) -> str:
    """
    Remove navigation menus, footers, and other repetitive content from markdown.

    This prevents navigation/footer content from polluting the vector database.
    """
    lines = markdown.split('\n')
    cleaned_lines = []
    skip_section = False

    # Patterns that indicate navigation/footer sections
    navigation_patterns = [
        r'^\s*\*\s*\[.*Zur Hauptnavigation.*\]',  # Skip "Zur Hauptnavigation"
        r'^\s*\*\s*\[.*Zur Ticketbuchung.*\]',    # Skip "Zur Ticketbuchung"
        r'^\s*\*\s*\[.*Zur Servicenavigation.*\]', # Skip "Zur Servicenavigation"
    ]

    footer_markers = [
        '## Unternehmen',
        '## Kontakt',
        '© Westbahn',
        'Cookiebot',
        '## Social Media',
        '## Quick Links',
        '## Footer',
    ]

    i = 0
    while i < len(lines):
        line = lines[i]

        # Check if this is a navigation link we should skip
        is_nav_link = any(re.match(pattern, line) for pattern in navigation_patterns)

        # Check if we're entering a footer section
        is_footer_marker = any(marker in line for marker in footer_markers)

        if is_nav_link:
            # Skip navigation links at the top
            i += 1
            continue

        if is_footer_marker:
            # Found footer marker - skip everything from here to end or next main heading
            skip_section = True

        if skip_section:
            # Check if we hit a new main section (single # heading)
            if line.startswith('# ') and not line.startswith('## '):
                # This is a new main section, stop skipping
                skip_section = False
                cleaned_lines.append(line)
            # Otherwise keep skipping
        else:
            cleaned_lines.append(line)

        i += 1

    # Remove social media icon links
    cleaned_text = '\n'.join(cleaned_lines)
    cleaned_text = re.sub(r'\[]\(https://www\.(instagram|facebook|youtube|twitter|linkedin)\.com[^\)]*\)', '', cleaned_text)

    # Remove cookie/tracking images
    cleaned_text = re.sub(r'!\[.*?\]\(.*?cookiebot.*?\)', '', cleaned_text, flags=re.IGNORECASE)
    cleaned_text = re.sub(r'!\[.*?\]\(.*?tracking.*?\)', '', cleaned_text, flags=re.IGNORECASE)

    return cleaned_text


def normalize_html_to_markdown(html: str, crawl4ai_markdown: str = None) -> str:
    """
    Convert HTML to Markdown.

    Args:
        html: Raw HTML content
        crawl4ai_markdown: Pre-converted markdown from Crawl4AI (preferred!)

    Returns:
        Clean markdown content
    """
    logger = get_logger()

    # If we have markdown from Crawl4AI, use it!
    # Crawl4AI's markdown is much better than readability for FAQs, tabs, accordions, etc.
    if crawl4ai_markdown:
        logger.info(f"Using Crawl4AI markdown ({len(crawl4ai_markdown)} characters)")

        # Remove navigation and footer sections
        markdown = _remove_navigation_footer(crawl4ai_markdown)

        # Clean up whitespace
        markdown = re.sub(r'\n\s*\n\s*\n+', '\n\n', markdown)
        markdown = markdown.strip()

        logger.info(f"Cleaned markdown: {len(markdown)} characters")
        return markdown

    # Fallback to old method if no Crawl4AI markdown available
    logger.info("Converting HTML to Markdown (fallback method)")

    try:
        # Use readability to extract main content
        doc = Document(html)
        clean_html = doc.summary()

        # Parse with BeautifulSoup for additional cleaning
        soup = BeautifulSoup(clean_html, 'lxml')

        # Remove unwanted elements
        for element in soup.find_all(['script', 'style', 'nav', 'footer', 'aside', 'iframe']):
            element.decompose()

        # Remove common cookie/privacy banners by class/id patterns
        unwanted_patterns = [
            'cookie', 'gdpr', 'privacy-banner', 'consent',
            'advertisement', 'ad-container', 'sidebar'
        ]
        for pattern in unwanted_patterns:
            for element in soup.find_all(class_=re.compile(pattern, re.I)):
                element.decompose()
            for element in soup.find_all(id=re.compile(pattern, re.I)):
                element.decompose()

        # Convert to markdown
        markdown = md(
            str(soup),
            heading_style="ATX",
            bullets="-",
            strip=['script', 'style']
        )

        # Clean up excessive whitespace
        markdown = re.sub(r'\n\s*\n\s*\n+', '\n\n', markdown)
        markdown = markdown.strip()

        logger.info(f"Converted to Markdown ({len(markdown)} characters)")
        return markdown

    except Exception as e:
        logger.error(f"Error normalizing HTML: {str(e)}")
        raise


def pdf_text_to_markdown(text: str) -> str:
    """
    Convert extracted PDF text to markdown format.
    Simple conversion: preserve paragraphs, add basic formatting.
    
    Args:
        text: Raw text extracted from PDF
    
    Returns:
        Formatted markdown string
    """
    logger = get_logger()
    logger.info("Converting PDF text to Markdown")
    
    try:
        # Clean up excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Preserve paragraph structure (double newlines)
        # Add basic formatting for headings (lines that are all caps or short)
        lines = text.split('\n')
        markdown_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                markdown_lines.append('')
                continue
            
            # Simple heuristic: if line is short and all caps, treat as heading
            if len(line) < 100 and line.isupper() and len(line.split()) <= 10:
                markdown_lines.append(f"## {line}")
            else:
                markdown_lines.append(line)
        
        markdown = '\n'.join(markdown_lines)
        
        # Clean up excessive whitespace again
        markdown = re.sub(r'\n\s*\n\s*\n+', '\n\n', markdown)
        markdown = markdown.strip()
        
        logger.info(f"Converted PDF text to Markdown ({len(markdown)} characters)")
        return markdown
        
    except Exception as e:
        logger.error(f"Error converting PDF text to Markdown: {str(e)}")
        raise
