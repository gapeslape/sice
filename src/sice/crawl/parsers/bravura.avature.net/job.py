def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # Job title extraction
    title_elem = soup.select_one('.banner__title')
    title = title_elem.get_text(strip=True) if title_elem else None

    # Job description (both text and HTML versions)
    description_text = None
    description_html = None
    desc_field_set = soup.select_one('.fieldSet.custom--field-description')
    
    if desc_field_set:
        desc_value_elem = desc_field_set.select_one('.fieldSetValue')
        if desc_value_elem:
            # Normalize whitespace for plain text version
            description_text = ' '.join(desc_value_elem.get_text(separator=' ', strip=True).split())
            
            # Resolve relative URLs for HTML version
            desc_html_copy = copy.deepcopy(desc_value_elem)
            for a in desc_html_copy.find_all('a', href=True):
                a['href'] = urljoin(base_url, a['href'])
            for img in desc_html_copy.find_all('img', src=True):
                img['src'] = urljoin(base_url, img['src'])
            
            description_html = desc_html_copy.decode_contents().strip()

    # Labeled metadata fields extraction
    fields = []
    seen_fields = set()
    field_sets = soup.select('.fieldSet')
    
    for fs in field_sets:
        # Skip the main description block as it's processed separately
        if 'custom--field-description' in fs.get('class', []):
            continue
            
        label_elem = fs.select_one('.fieldSetLabel')
        value_elem = fs.select_one('.fieldSetValue')
        
        if label_elem and value_elem:
            # Extract and clean label (remove trailing colon and whitespace)
            label_text = label_elem.get_text(strip=True).rstrip(':').strip()
            # Normalize whitespace in value
            value_text = ' '.join(value_elem.get_text(separator=' ', strip=True).split())
            
            if label_text and value_text:
                field_pair = (label_text, value_text)
                # Preserve on-page order and deduplicate identical label/value pairs
                if field_pair not in seen_fields:
                    fields.append({'label': label_text, 'value': value_text})
                    seen_fields.add(field_pair)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }