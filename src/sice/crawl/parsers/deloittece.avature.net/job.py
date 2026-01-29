def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    if not html:
        return {
            "title": None,
            "description_text": None,
            "description_html": None,
            "fields": []
        }

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Job Title
    # Looking for the title in the banner as it's the most prominent and specific to the job
    title_elem = soup.select_one('.banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None

    # Extract Fields (Metadata)
    # These are usually in the "General Information" section (icon-info)
    fields = []
    seen_fields = set()
    
    # Target elements that have both a label and a value
    field_elements = soup.select('.article__content__view__field')
    for field_elem in field_elements:
        label_elem = field_elem.select_one('.article__content__view__field__label')
        value_elem = field_elem.select_one('.article__content__view__field__value')
        
        if label_elem and value_elem:
            label = label_elem.get_text(strip=True)
            value = value_elem.get_text(strip=True)
            
            if label and value:
                pair = (label, value)
                if pair not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add(pair)

    # Extract Description
    # The description is typically in the article with icon-description
    desc_container = soup.select_one('.article--details.icon-description .article__content')
    
    description_text = None
    description_html = None
    
    if desc_container:
        # For description_html, we need to resolve relative URLs
        # Work on a copy to avoid modifying the original soup if needed, 
        # but here we can just modify and then extract string.
        
        # Resolve links
        for a in desc_container.find_all('a', href=True):
            a['href'] = urljoin(base_url, a['href'])
        
        # Resolve images
        for img in desc_container.find_all('img', src=True):
            img['src'] = urljoin(base_url, img['src'])
            
        description_html = str(desc_container.decode_contents()).strip()
        
        # For description_text, normalize whitespace
        text = desc_container.get_text(separator=' ')
        description_text = ' '.join(text.split())

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }