def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re
    import copy

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Fields and metadata-based title
    fields = []
    seen_fields = set()
    field_title = None
    
    # Standard Avature field containers
    field_divs = soup.find_all('div', class_='article__content__view__field')
    for div in field_divs:
        label_div = div.find('div', class_='article__content__view__field__label')
        value_div = div.find('div', class_='article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True)
            value = value_div.get_text(strip=True)
            
            if label and value:
                # Preserve on-page order and deduplicate identical pairs
                pair = (label, value)
                if pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(pair)
                
                # Heuristic: the job title is often a field named "Name" or "Job Title"
                if not field_title and label.lower() in ('name', 'job title', 'title', 'position'):
                    field_title = value

    # 2. Extract Job Title
    title = None
    # Priority 1: OpenGraph title (usually contains specific job name)
    og_title = soup.find('meta', property='og:title')
    if og_title and og_title.get('content'):
        title = og_title['content'].strip()
    
    # Priority 2: Title found in specific metadata fields
    if not title:
        title = field_title
        
    # Priority 3: Standard meta title
    if not title:
        meta_title = soup.find('meta', attrs={'name': 'title'})
        if meta_title and meta_title.get('content'):
            title = meta_title['content'].strip()

    # 3. Extract Job Description
    description_text = None
    description_html = None
    desc_value_div = None
    
    # Strategy: Find the article/section dedicated to the description
    for article in soup.find_all('article'):
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        header_text = header.get_text().lower() if header else ""
        if 'description' in header_text:
            # Look for the primary value div (the one without a label)
            for div in article.find_all('div', class_='article__content__view__field'):
                if not div.find('div', class_='article__content__view__field__label'):
                    desc_value_div = div.find('div', class_='article__content__view__field__value')
                    if desc_value_div:
                        break
            if not desc_value_div:
                desc_value_div = article.find('div', class_='article__content__view__field__value')
            if desc_value_div:
                break
                
    # Fallback: specific tokenized class often used for main content
    if not desc_value_div:
        desc_div = soup.find('div', class_='tf_replaceFieldVideoTokens')
        if desc_div:
            desc_value_div = desc_div.find('div', class_='article__content__view__field__value')

    if desc_value_div:
        # Resolve all relative URLs in the description HTML
        desc_html_copy = copy.deepcopy(desc_value_div)
        for tag in desc_html_copy.find_all(True, href=True):
            tag['href'] = urljoin(base_url, tag['href'])
        for tag in desc_html_copy.find_all(True, src=True):
            tag['src'] = urljoin(base_url, tag['src'])
            
        description_html = str(desc_html_copy)
        # Normalize whitespace: collapse all sequences of whitespace into a single space
        description_text = ' '.join(desc_value_div.get_text(separator=' ').split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }