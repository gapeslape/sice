def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    import urllib.parse

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the specific job title element identified in the ground truth
    title_elem = soup.select_one('h1.headerBannerTitle')
    title = title_elem.get_text(strip=True) if title_elem else None

    # 2. Extract Job Description
    # The description is contained within the .jobDetailDescription div
    description_elem = soup.select_one('.jobDetailDescription')
    description_text = None
    description_html = None

    if description_elem:
        # Resolve relative URLs to absolute URLs for all tags with href or src attributes
        for tag in description_elem.find_all(True):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urllib.parse.urljoin(base_url, tag[attr])
        
        # Extract normalized plain text
        # Using a space separator ensures words from adjacent blocks don't merge
        raw_text = description_elem.get_text(separator=' ')
        description_text = " ".join(raw_text.split())
        
        # Extract raw HTML string of the section
        description_html = str(description_elem)

    # 3. Extract Metadata Fields
    fields = []
    seen_fields = set()
    
    # Locate all elements representing labels in the metadata section
    label_elems = soup.select('.fieldSetLabel')
    for label_elem in label_elems:
        # Clean the label (strip whitespace and trailing colons)
        label = label_elem.get_text(strip=True).rstrip(':').strip()
        
        # Locate the corresponding value element, usually a sibling or within the same parent container
        value_elem = label_elem.find_next_sibling(class_='fieldSetValue')
        if not value_elem:
            value_elem = label_elem.parent.find(class_='fieldSetValue')
            
        if label and value_elem:
            # Normalize the value text content
            value = " ".join(value_elem.get_text(separator=' ').split())
            
            if value:
                # Deduplicate label/value pairs and skip empty entries
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({
                        "label": label,
                        "value": value
                    })
                    seen_fields.add(field_pair)

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }