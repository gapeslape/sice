def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the banner title as seen in the example structure
    title_elem = soup.find(class_='banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None
    
    # Fallback to meta tags if the specific class is missing
    if not title:
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            title = meta_title.get('content')

    # 2. Extract Description
    # Targeting the itemprop="description" section
    desc_elem = soup.find(attrs={"itemprop": "description"})
    description_text = None
    description_html = None

    if desc_elem:
        # Normalize whitespace for the plain text version
        description_text = " ".join(desc_elem.get_text(separator=' ').split())
        
        # Create a deep copy to resolve relative URLs without affecting the main soup
        desc_copy = copy.copy(desc_elem)
        for tag in desc_copy.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html = str(desc_copy)

    # 3. Extract Fields
    # Targeting structured metadata fields using data-map attributes from the example
    fields = []
    seen = set()
    
    # Find all title elements and their corresponding value elements
    title_spans = soup.find_all(attrs={"data-map": "item-title"})
    for ts in title_spans:
        # Find the next value element in the DOM
        vs = ts.find_next(attrs={"data-map": "item-value"})
        
        if vs:
            # Clean label (remove trailing colons) and extract value
            label = ts.get_text(strip=True).rstrip(':').strip()
            value = vs.get_text(strip=True)
            
            if label and value:
                # Deduplicate and preserve order
                if (label, value) not in seen:
                    fields.append({"label": label, "value": value})
                    seen.add((label, value))

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }