def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract title
    title = None
    title_elem = soup.find(class_='banner__title')
    if title_elem:
        title = title_elem.get_text(strip=True) or None
    
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip() or None
            
    if not title:
        title = soup.title.get_text(strip=True) if soup.title else None

    # Extract metadata fields
    fields = []
    seen = set()
    label_elements = soup.find_all(class_='article--details__label')
    for label_el in label_elements:
        label = label_el.get_text(strip=True).rstrip(':').strip()
        # Look for value in next sibling or within the same parent
        value_el = label_el.find_next_sibling(class_='article--details__value')
        if not value_el:
            parent = label_el.parent
            if parent:
                value_el = parent.find(class_='article--details__value')
        
        if value_el:
            value = value_el.get_text(strip=True)
            if label and value:
                if (label, value) not in seen:
                    fields.append({'label': label, 'value': value})
                    seen.add((label, value))

    # Extract description
    desc_node = soup.find(class_='article__content--description') or soup.find(attrs={'itemprop': 'description'})
    description_text = None
    description_html = None

    if desc_node:
        # text version: normalize whitespace
        description_text = ' '.join(desc_node.get_text().split())
        
        # HTML version: resolve relative URLs
        for tag in desc_node.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html = str(desc_node)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }