def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Job Title
    # Priority: Specific banner title, then general job-title class, then first h1
    title = None
    title_elem = soup.select_one('h2.banner__text__title')
    if not title_elem:
        title_elem = soup.select_one('.job-title, h1')
    
    if title_elem:
        # Get text and clean up whitespace and common noise (like trailing dots found in some templates)
        title = title_elem.get_text(separator=' ', strip=True)
        title = re.sub(r'\s*\.\s*$', '', title)
        title = ' '.join(title.split())
    
    # 2. Extract Fields and Description
    # We differentiate metadata fields from description based on the presence of label containers.
    fields = []
    seen_fields = set()
    description_html_parts = []
    description_text_parts = []

    # Focus on the main content area
    container = soup.select_one('#main-panel, .main__content, main') or soup.body or soup

    # Avature structure typically uses .article for sections
    articles = container.select('.article')
    for article in articles:
        # Check if this section contains labeled metadata fields
        field_divs = article.select('.article__content__view__field')
        labeled_fields_in_article = []
        
        for f_div in field_divs:
            label_elem = f_div.select_one('.article__content__view__field__label')
            value_elem = f_div.select_one('.article__content__view__field__value')
            if label_elem and value_elem:
                l_text = label_elem.get_text(strip=True).rstrip(':')
                v_text = value_elem.get_text(strip=True)
                if l_text and v_text:
                    labeled_fields_in_article.append({"label": l_text, "value": v_text})

        if labeled_fields_in_article:
            # If labels were found, treat this as a metadata section and extract fields
            for field in labeled_fields_in_article:
                pair = (field['label'], field['value'])
                if pair not in seen_fields:
                    fields.append(field)
                    seen_fields.add(pair)
            # Skip adding metadata-heavy sections to the general description
            continue
        
        # If no labels were found, treat the article as part of the job description
        # Resolve relative URLs for links and images within the description section
        for tag in article.find_all(['a', 'img']):
            if tag.name == 'a' and tag.get('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.get('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html_parts.append(str(article))
        description_text_parts.append(article.get_text(separator=' ', strip=True))

    # 3. Finalize Return Values
    description_html = "\n".join(description_html_parts) if description_html_parts else None
    
    # Normalize whitespace for plain text version
    raw_text = "\n".join(description_text_parts) if description_text_parts else None
    description_text = " ".join(raw_text.split()) if raw_text else None

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }