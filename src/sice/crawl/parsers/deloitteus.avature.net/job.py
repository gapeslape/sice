def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    import urllib.parse
    import re

    soup = BeautifulSoup(html, 'html.parser')
    
    # Extract Title: Target the specific header title as defined in the example structure
    title = None
    title_elem = soup.select_one('h2.article__header__text__title, h1.article__header__text__title, h1')
    if title_elem:
        title = title_elem.get_text(strip=True)

    # Extract Description: Target the main article view container
    desc_div = soup.find('div', class_='article__view')
    description_html = None
    description_text = None
    
    if desc_div:
        # Resolve relative URLs to absolute using base_url for links and images
        for tag in desc_div.find_all(['a', 'img']):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urllib.parse.urljoin(base_url, tag[attr])
            
        description_html = str(desc_div)
        # Normalize whitespace: collapse multiple whitespace characters into a single space
        description_text = ' '.join(desc_div.get_text().split())

    # Extract Fields: metadata fields (location, IDs, etc.)
    fields = []
    seen = set()

    def add_field(label, value):
        l = label.strip().strip(':').strip()
        v = value.strip()
        if l and v:
            if (l, v) not in seen:
                fields.append({'label': l, 'value': v})
                seen.add((l, v))

    # 1. Location field from header
    loc_elem = soup.find(class_='article__header--locations')
    if loc_elem:
        loc_text = loc_elem.get_text(strip=True)
        if loc_text:
            add_field('Location', loc_text)

    # 2. Labeled metadata fields from the description/details section
    if desc_div:
        for item in desc_div.find_all('div', class_='article__view__item'):
            title_span = item.find('span', class_='field-title')
            value_span = item.find('span', class_='field-value')
            
            label = title_span.get_text(strip=True) if title_span else ""
            value = value_span.get_text(strip=True) if value_span else ""
            
            # If the label is explicitly provided in the title span
            if label:
                add_field(label, value)
            # If the label is empty but the value contains a "Label: Value" pattern (e.g., Requisition code)
            elif value and ':' in value:
                # Heuristic: only treat as a field if the prefix is short (likely a label)
                parts = value.split(':', 1)
                if len(parts[0]) < 40:
                    add_field(parts[0], parts[1])

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }