def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract job title (prioritize the specific banner title from the example)
    title = None
    title_el = soup.select_one('.banner__title')
    if title_el:
        title = title_el.get_text(strip=True)
    
    # Fallback to Open Graph title if banner title is missing
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip() or None

    # Extract job description
    desc_el = soup.select_one('[itemprop="description"]')
    description_text = None
    description_html = None

    if desc_el:
        # Normalize whitespace for text version
        description_text = " ".join(desc_el.get_text().split())
        
        # Resolve relative URLs in the HTML version
        for tag in desc_el.find_all(['a', 'img', 'iframe']):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        
        description_html = str(desc_el)

    # Extract metadata fields (location, department, etc.)
    fields = []
    seen_pairs = set()
    
    # Based on example_job.html, fields are in elements with the 'paragraph' class 
    # and contain a <strong> tag for the label.
    field_elements = soup.select('.paragraph')
    for el in field_elements:
        strong = el.find('strong')
        if strong:
            label_raw = strong.get_text(strip=True)
            label = label_raw.rstrip(':').strip()
            
            # The value is typically the text following the label in the same container
            full_text = el.get_text(strip=True)
            if full_text.startswith(label_raw):
                value = full_text[len(label_raw):].strip().lstrip(':').strip()
                
                if label and value:
                    if (label, value) not in seen_pairs:
                        fields.append({'label': label, 'value': value})
                        seen_pairs.add((label, value))

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }