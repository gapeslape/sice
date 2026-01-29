def parse_job_page(html, base_url):
    import re
    from urllib.parse import urljoin
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    title = None
    # Prioritize the job-specific title element in the banner
    title_elem = soup.select_one('.banner__text__title')
    if not title_elem:
        title_elem = soup.select_one('h1')
    if title_elem:
        title = title_elem.get_text(strip=True)

    # 2. Extract Fields (Metadata)
    fields = []
    seen_fields = set()
    # Metadata fields are typically structured in dl/dt/dd pairs within specific containers
    for field_dl in soup.select('dl.article__content__view__field'):
        label_elem = field_dl.select_one('.article__content__view__field__label')
        value_elem = field_dl.select_one('.article__content__view__field__value')
        
        if label_elem and value_elem:
            label = label_elem.get_text(strip=True).rstrip(':').strip()
            value = value_elem.get_text(strip=True)
            if label and value:
                # Deduplicate based on label/value pair while preserving order
                if (label, value) not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add((label, value))

    # 3. Extract Description (HTML and Text)
    description_html_parts = []
    description_text_parts = []
    
    # Identify description articles (excluding metadata blocks which contain dl elements)
    for article in soup.select('.article--details'):
        # Skip if it's clearly a metadata block (contains field labels)
        if article.select_one('dl.article__content__view__field'):
            continue
            
        # Resolve relative URLs to absolute in the current article scope
        for tag in article.find_all(['a', 'img', 'link', 'source']):
            for attr in ['href', 'src', 'data-src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        
        # Look for section header and content
        header = article.select_one('.article__header__text__title, h3, h2')
        content = article.select_one('.article__content, .article__content__view')
        
        if not content:
            # Fallback for articles that might contain text but don't follow the header/content split
            text = article.get_text(separator=' ', strip=True)
            if text and not article.select_one('dl'):
                description_text_parts.append(text)
                description_html_parts.append(str(article))
            continue
            
        # Accumulate HTML for description_html
        section_html = ""
        if header:
            section_html += str(header)
        section_html += str(content)
        description_html_parts.append(section_html)
        
        # Accumulate text for description_text (header is included via article.get_text)
        section_text = article.get_text(separator=' ', strip=True)
        if section_text:
            description_text_parts.append(section_text)

    # Combine parts and normalize
    description_html = "\n".join(description_html_parts) if description_html_parts else None
    
    raw_text = "\n\n".join(description_text_parts) if description_text_parts else None
    description_text = None
    if raw_text:
        # Normalize whitespace as requested
        description_text = re.sub(r'\s+', ' ', raw_text).strip()

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }