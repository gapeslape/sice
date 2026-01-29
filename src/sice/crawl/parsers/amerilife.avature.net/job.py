def parse_job_page(html, base_url):
    import re
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Title
    title = None
    title_elem = soup.select_one('.banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    else:
        # Fallback to meta title or page title if specific header is missing
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title['content'].strip()
        elif soup.title:
            title = soup.title.get_text(strip=True)

    # Extract Description
    description_text = None
    description_html = None
    desc_elem = soup.select_one('[itemprop="description"]')

    if desc_elem:
        # Resolve relative URLs to absolute
        for tag in desc_elem.find_all(attrs={'href': True}):
            tag['href'] = urljoin(base_url, tag['href'])
        for tag in desc_elem.find_all(attrs={'src': True}):
            tag['src'] = urljoin(base_url, tag['src'])

        # HTML
        description_html = str(desc_elem)

        # Text
        text_content = desc_elem.get_text(separator=' ', strip=True)
        description_text = re.sub(r'\s+', ' ', text_content)

    # Extract Fields
    fields = []
    seen_labels = set()
    
    # Look for paragraphs that are likely field containers
    # Based on example structure: p.paragraph > span > strong (Label) + sibling span (Value)
    potential_fields = soup.select('.article__content .paragraph')
    
    for p in potential_fields:
        label_strong = p.select_one('span > strong')
        if not label_strong:
            continue

        raw_label = label_strong.get_text(strip=True)
        label = raw_label.rstrip(':')
        
        if not label:
            continue

        # Value extraction: try the next sibling span first
        value = ""
        label_span = label_strong.parent
        if label_span:
            value_span = label_span.find_next_sibling('span')
            if value_span:
                value = value_span.get_text(strip=True)
            else:
                # Fallback: get full text and subtract label
                full_text = p.get_text(separator=' ', strip=True)
                # Simple heuristic to remove the label prefix
                clean_raw_label = re.sub(r'\s+', ' ', raw_label)
                if full_text.startswith(clean_raw_label):
                    value = full_text[len(clean_raw_label):].strip()
        
        if value and label not in seen_labels:
            fields.append({'label': label, 'value': value})
            seen_labels.add(label)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }