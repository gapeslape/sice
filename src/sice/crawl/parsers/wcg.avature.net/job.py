def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    title = None
    # Priority 1: Specific banner title class (found in example)
    title_elem = soup.find(class_='banner__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Priority 2: Open Graph title
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title['content'].strip()
            
    # Priority 3: Main header tags
    if not title:
        h1 = soup.find('h1')
        if h1:
            title = h1.get_text(strip=True)

    # 2. Extract Job Description
    desc_elem = soup.find(class_='article__content__description') or soup.find(itemprop='description')
    
    description_text = None
    description_html = None
    
    if desc_elem:
        # Resolve relative URLs for description_html
        for tag in desc_elem.find_all(True):
            if tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html = str(desc_elem)
        
        # Normalize whitespace for description_text
        raw_text = desc_elem.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())

    # 3. Extract Metadata Fields
    fields = []
    seen_fields = set()
    
    # Identify content blocks, specifically excluding the description
    containers = soup.find_all(class_='article__content')
    for container in containers:
        # Skip description container to avoid extracting fields from general text
        if 'article__content__description' in container.get('class', []) or container.find(itemprop='description'):
            continue
            
        # Look for field patterns (e.g., <p class="paragraph"><strong>Label:</strong> Value</p>)
        for item in container.find_all(['p', 'li', 'div'], class_=['paragraph', 'field']):
            strong = item.find('strong') or item.find(class_='label')
            if strong:
                label_raw = strong.get_text(separator=' ', strip=True)
                label = label_raw.rstrip(':').strip()
                
                # Get full text and extract the value part by subtracting the label
                full_text = item.get_text(separator=' ', strip=True)
                if full_text.startswith(label_raw):
                    value = full_text[len(label_raw):].strip().lstrip(':').strip()
                else:
                    # Fallback if label is not at the start: collect siblings after strong
                    value_parts = []
                    for sibling in strong.next_siblings:
                        if hasattr(sibling, 'get_text'):
                            value_parts.append(sibling.get_text(separator=' ', strip=True))
                        else:
                            value_parts.append(str(sibling).strip())
                    value = ' '.join(v for v in value_parts if v).strip().lstrip(':').strip()
                
                if label and value:
                    field_key = (label, value)
                    if field_key not in seen_fields:
                        fields.append({'label': label, 'value': value})
                        seen_fields.add(field_key)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }