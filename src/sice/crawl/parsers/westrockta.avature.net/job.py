def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    if not html:
        return {
            'title': None,
            'description_text': None,
            'description_html': None,
            'fields': []
        }

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Fields
    # Metadata fields are structured as label/value pairs in specific containers.
    fields = []
    seen_fields = set()
    # We target elements that have both a label and a value container.
    for field_div in soup.find_all(class_='article__content__view__field'):
        label_div = field_div.find(class_='article__content__view__field__label')
        value_div = field_div.find(class_='article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True)
            value = value_div.get_text(strip=True)
            if label and value:
                # Deduplicate while preserving order
                pair = (label, value)
                if pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(pair)

    # 2. Extract Title
    title = None
    # Priority 1: Use specific fields if they contain the job title
    for f in fields:
        if f['label'].lower() in ['posting job title', 'job title']:
            title = f['value']
            break
            
    # Priority 2: OpenGraph title (usually clean)
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
            
    # Priority 3: Main heading (h1)
    if not title:
        h1 = soup.find('h1')
        if h1:
            title = h1.get_text(strip=True)
            # Remove common page-specific suffixes
            title = re.sub(r'\s+Job detail$', '', title, flags=re.IGNORECASE)
            
    # Priority 4: Page title tag
    if not title:
        title_tag = soup.find('title')
        if title_tag:
            # Often formatted as "Title - Site Name"
            title = title_tag.get_text(strip=True).split(' - ')[0]

    # 3. Extract Description
    description_text = None
    description_html = None
    
    # Identify the section containing the job description (often titled "Description")
    desc_article = None
    for article in soup.find_all('article'):
        header = article.find(['h2', 'h3', 'h4', 'h1'])
        if header and any(word in header.get_text() for word in ['Description', 'Requirements']):
            if article.find(class_='article__content__view'):
                desc_article = article
                break
    
    if desc_article:
        content_div = desc_article.find(class_='article__content__view')
        if content_div:
            # Handle absolute URLs for relative links and images
            desc_soup = BeautifulSoup(str(content_div), 'html.parser')
            for tag in desc_soup.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            description_html = str(desc_soup)
            
            # Extract and normalize plain text
            description_text = content_div.get_text(separator=' ', strip=True)
            description_text = ' '.join(description_text.split())
    
    # Fallback: if no specific article header matches, look for value blocks without labels
    if not description_html:
        desc_parts_text = []
        desc_parts_html = []
        for field_div in soup.find_all(class_='article__content__view__field'):
            if not field_div.find(class_='article__content__view__field__label'):
                value_div = field_div.find(class_='article__content__view__field__value')
                if value_div:
                    desc_parts_text.append(value_div.get_text(separator=' ', strip=True))
                    
                    val_soup = BeautifulSoup(str(value_div), 'html.parser')
                    for tag in val_soup.find_all(['a', 'img']):
                        if tag.name == 'a' and tag.has_attr('href'):
                            tag['href'] = urljoin(base_url, tag['href'])
                        if tag.has_attr('src'):
                            tag['src'] = urljoin(base_url, tag['src'])
                    desc_parts_html.append(str(val_soup))
        
        if desc_parts_text:
            description_text = ' '.join(' '.join(desc_parts_text).split())
            description_html = '\n'.join(desc_parts_html)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }