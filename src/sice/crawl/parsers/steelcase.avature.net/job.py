def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Title
    # Targeting the h2.banner__title which is the prominent job title on the page
    title_elem = soup.select_one('.banner__title')
    title = title_elem.get_text(strip=True) if title_elem else None
    
    # 2. Extract Description
    description_elem = soup.select_one('.article__content--jobDescription')
    description_text = None
    description_html = None
    
    if description_elem:
        # Normalize whitespace for plain text version
        description_text = " ".join(description_elem.get_text().split())
        
        # Resolve relative URLs to absolute in HTML version
        import copy
        desc_html_copy = copy.copy(description_elem)
        for tag in desc_html_copy.find_all(True):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        
        # Get the inner HTML content as a string
        # decode_contents() returns the inner HTML
        description_html = desc_html_copy.decode_contents().strip()

    # 3. Extract Fields
    fields = []
    seen_fields = set()
    
    # Metadata fields are in .article__content--jobdetail
    job_detail_section = soup.select_one('.article__content--jobdetail')
    if job_detail_section:
        paragraphs = job_detail_section.find_all('p', class_='paragraph')
        for p in paragraphs:
            label_elem = p.find('strong', class_='label--style1')
            if label_elem:
                label = label_elem.get_text(strip=True).rstrip(':').strip()
                # The value is the text following the strong tag
                # We use string=True to get the direct text node after the strong tag
                value = "".join(p.find_all(string=True, recursive=False)).strip()
                
                if label and value:
                    field_pair = (label, value)
                    if field_pair not in seen_fields:
                        fields.append({"label": label, "value": value})
                        seen_fields.add(field_pair)

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }