def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the h2 in the banner as per the requirement to get the job title, not the page title.
    title_elem = soup.select_one('h2.banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None

    # 2. Extract Fields (Metadata)
    # Fields are short descriptions like location, experience, etc., typically found in the banner.
    fields = []
    seen_fields = set()
    
    # Labeled fields in the banner
    banner_items = soup.select('.banner__text__data__item')
    for item in banner_items:
        label_elem = item.find('strong')
        if label_elem:
            label = label_elem.get_text(strip=True).rstrip(':')
            # Extract the value by removing the label text from the item's total text
            value = item.get_text(strip=True).replace(label_elem.get_text(strip=True), '').strip()
            
            if label and value:
                # Deduplicate and preserve order
                if (label, value) not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add((label, value))

    # 3. Extract Job Description
    # The description is composed of several sections within the main content area.
    # We target the container that holds the actual job details.
    description_container = soup.select_one('.main__content')
    
    description_html = None
    description_text = None

    if description_container:
        # Create a working copy to avoid mutating the original soup
        import copy
        content = copy.copy(description_container)
        
        # Remove UI elements and non-description sections (Apply buttons, Contact, etc.)
        for junk in content.select('.article--apply, .article--joinus, .article--contact, .button-bar'):
            junk.decompose()
            
        # Resolve relative URLs to absolute using the base_url
        for a in content.find_all('a', href=True):
            a['href'] = urljoin(base_url, a['href'])
        for img in content.find_all('img', src=True):
            img['src'] = urljoin(base_url, img['src'])
            
        # Extract HTML string of the cleaned description
        description_html = str(content)
        
        # Extract plain text and normalize whitespace
        # Use a separator to prevent words from sticking together
        raw_text = content.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }