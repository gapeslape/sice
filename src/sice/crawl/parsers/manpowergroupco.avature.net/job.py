def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Job Title from the banner area as defined in the template
    title_elem = soup.select_one('.banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None

    fields = []
    description_text = None
    description_html = None
    
    seen_fields = set()
    
    # Iterate through all field elements found in the article sections
    for field_div in soup.select('.article__content__view__field'):
        label_elem = field_div.select_one('.article__content__view__field__label')
        value_elem = field_div.select_one('.article__content__view__field__value')
        
        if not label_elem or not value_elem:
            continue
            
        label = label_elem.get_text(strip=True)
        # Skip fields with empty labels per requirements
        if not label:
            continue
            
        # Extract and normalize whitespace for the field value
        value_raw_text = value_elem.get_text()
        value_text = " ".join(value_raw_text.split())
        
        # Skip fields with empty values per requirements
        if not value_text:
            continue
            
        # Identify the job description by its specific label in the template
        if label.lower() == 'descripción':
            if description_text is None:
                description_text = value_text
                
                # Resolve relative URLs to absolute in the description HTML section
                for attr in ['href', 'src']:
                    for tag in value_elem.find_all(attrs={attr: True}):
                        tag[attr] = urljoin(base_url, tag[attr])
                
                # Extract the inner HTML string of the description value container
                description_html = "".join([str(c) for c in value_elem.contents]).strip()
            # Description is handled separately and not included in the fields list
            continue
            
        # Deduplicate field pairs while preserving the original order on the page
        field_key = (label, value_text)
        if field_key not in seen_fields:
            fields.append({
                'label': label,
                'value': value_text
            })
            seen_fields.add(field_key)

    # Defensive check: if title wasn't found in the banner, attempt to retrieve it from the 'Nombre' field
    if not title:
        for f in fields:
            if f['label'].lower() == 'nombre':
                title = f['value']
                break

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }