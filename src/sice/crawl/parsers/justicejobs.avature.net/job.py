def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    if not html:
        return {
            'title': None,
            'description_text': None,
            'description_html': None,
            'fields': []
        }

    soup = BeautifulSoup(html, 'html.parser')

    # Job Title extraction: prioritize the banner title or the first H1
    title_el = soup.find('h2', class_='banner__text__title')
    if not title_el:
        title_el = soup.find('h1')
    
    title = title_el.get_text(strip=True) if title_el else None

    fields = []
    seen_field_pairs = set()
    description_text = None
    description_html = None

    # Labels that typically identify the main job description block
    description_labels = {'job description', 'description', 'vacancy description', 'job summary'}

    # Extract labeled fields from the page structure
    # In the target template, fields are within divs with class 'article__content__view__field'
    field_containers = soup.find_all('div', class_='article__content__view__field')
    
    for container in field_containers:
        label_el = container.find('div', class_='article__content__view__field__label')
        value_el = container.find('div', class_='article__content__view__field__value')
        
        if not value_el:
            continue
            
        label = label_el.get_text(strip=True) if label_el else ""
        value_text = value_el.get_text(strip=True)
        
        # Skip fields with empty values or labels as per requirements
        if not value_text:
            continue
            
        # Check if this field corresponds to the primary job description
        if label.lower() in description_labels and not description_text:
            # Extract plain text and normalize whitespace
            description_text = " ".join(value_el.get_text().split())
            
            # Extract and process HTML for description, resolving relative URLs
            # Using a temporary soup object to isolate modifications
            desc_val_soup = BeautifulSoup(str(value_el), 'html.parser')
            val_div = desc_val_soup.find('div')
            if val_div:
                for tag in val_div.find_all(True):
                    for attr in ['href', 'src']:
                        if tag.has_attr(attr):
                            tag[attr] = urljoin(base_url, tag[attr])
                # Extract the inner HTML content of the value container
                description_html = "".join([str(c) for c in val_div.contents]).strip()
        else:
            # Treat as a metadata field if a label exists
            if not label:
                continue
                
            field_pair = (label, value_text)
            # Deduplicate same label/value pairs while preserving order
            if field_pair not in seen_field_pairs:
                fields.append({'label': label, 'value': value_text})
                seen_field_pairs.add(field_pair)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }