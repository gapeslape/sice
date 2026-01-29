def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the specific banner title from the example structure
    title = None
    title_elem = soup.select_one('.banner__title.banner__title--details')
    if not title_elem:
        title_elem = soup.select_one('.banner__title')
    
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to OpenGraph title if visual title is missing
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')

    # 2. Extract Fields (Labeled Metadata)
    # Target structured fields like Location, Job Number, etc.
    fields = []
    seen_fields = set()
    
    # In the example, fields are within .article__content__view__field elements
    for field_div in soup.select('.article__content__view__field'):
        # Skip the container that holds the main job description (rich text)
        if 'article__content--rich-text' in field_div.get('class', []):
            continue
            
        label_elem = field_div.select_one('.article__content__view__field__label')
        value_elem = field_div.select_one('.article__content__view__field__value')
        
        if label_elem and value_elem:
            l_text = label_elem.get_text(strip=True).rstrip(':').strip()
            v_text = value_elem.get_text(strip=True)
            
            if l_text and v_text:
                if (l_text, v_text) not in seen_fields:
                    fields.append({'label': l_text, 'value': v_text})
                    seen_fields.add((l_text, v_text))

    # 3. Extract Description (Text and HTML)
    description_text = None
    description_html = None
    
    # Target the rich text section as identified in the example
    desc_container = soup.select_one('.article__content--rich-text')
    if desc_container:
        # Resolve relative URLs to absolute within the description section
        for tag in desc_container.find_all(['a', 'img', 'iframe', 'source', 'video']):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        
        # description_html: use the specific value div if present, else the whole section
        val_div = desc_container.select_one('.article__content__view__field__value')
        description_html = str(val_div) if val_div else str(desc_container)
        
        # description_text: normalize whitespace by splitting and joining
        raw_text = desc_container.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }