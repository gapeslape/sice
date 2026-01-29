def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import json
    import re

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extraction Helpers
    def clean_whitespace(text):
        if not text:
            return None
        return " ".join(text.split())

    # 2. Separation of Fields and Description
    # In Avature (the platform for the example), metadata is in specific article tags.
    fields = []
    seen_fields = set()
    desc_html_parts = []
    desc_text_parts = []
    
    articles = soup.find_all('article', class_='article--details')
    if not articles:
        # Fallback to main content areas if no structured articles are found
        main_content = soup.find('main') or soup.find('div', id='main') or soup.find('body') or soup
        articles = [main_content]
    
    # Avature usually uses a specific class for the metadata grid
    has_meta_grid = any('regular-fields--cols-2Z' in a.get('class', []) for a in articles)
    
    for i, article in enumerate(articles):
        # Heuristic: Metadata is in the article with the grid class, or the first article if none have it
        is_metadata = False
        if has_meta_grid:
            if 'regular-fields--cols-2Z' in article.get('class', []):
                is_metadata = True
        elif i == 0:
            # Check if it actually contains fields before assuming it's the metadata block
            if article.find(class_='article__content__view__field'):
                is_metadata = True
        
        if is_metadata:
            # Extract structured metadata fields
            field_divs = article.find_all(class_='article__content__view__field')
            for div in field_divs:
                lbl_div = div.find(class_='article__content__view__field__label')
                val_div = div.find(class_='article__content__view__field__value')
                if lbl_div and val_div:
                    label = lbl_div.get_text(strip=True)
                    value = val_div.get_text(strip=True)
                    if label and value and (label, value) not in seen_fields:
                        fields.append({'label': label, 'value': value})
                        seen_fields.add((label, value))
        else:
            # This article is part of the job description
            # Resolve relative URLs for links and images
            for tag in article.find_all(['a', 'img', 'link']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
                elif tag.name == 'link' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
            
            # Target the inner content view if present, otherwise use the whole article
            content_view = article.find(class_='article__content__view') or article
            desc_html_parts.append(str(content_view))
            # Use separator to prevent text merging (e.g., between label and value if present)
            desc_text_parts.append(content_view.get_text(separator=' '))

    description_html = "\n".join(desc_html_parts) if desc_html_parts else None
    description_text = clean_whitespace(" ".join(desc_text_parts)) if desc_text_parts else None

    # 3. Job Title Extraction
    title = None
    # Priority 1: Specifically labeled "Job Title" field in metadata
    for f in fields:
        if f['label'].lower() == 'job title':
            title = f['value']
            break
    
    # Priority 2: JSON-LD JobPosting data
    if not title:
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                if isinstance(data, list):
                    data = data[0]
                if isinstance(data, dict) and data.get('@type') == 'JobPosting':
                    title = data.get('title')
                    if title:
                        break
            except:
                continue
                
    # Priority 3: Meta tags (OG or Title)
    if not title:
        og_title = soup.find('meta', property='og:title') or soup.find('meta', name='title')
        if og_title and og_title.get('content'):
            title = og_title['content'].strip()
            
    # Priority 4: Page title or H1 (Defensive)
    if not title:
        h1 = soup.find('h1')
        if h1:
            title = h1.get_text(strip=True)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }