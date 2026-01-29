def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import json
    import copy
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # --- Title Extraction ---
    title = None
    # Prioritize the visual job title in the header banner
    title_elem = soup.select_one('.headerBannerTitle span')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to OpenGraph title (often contains the full title including ID)
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
            
    # Fallback to JSON-LD metadata
    if not title:
        json_ld = soup.find('script', type='application/ld+json')
        if json_ld:
            try:
                data = json.loads(json_ld.string)
                if isinstance(data, dict):
                    title = data.get('title')
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get('@type') == 'JobPosting':
                            title = item.get('title')
                            break
            except:
                pass

    # --- Description Extraction ---
    description_text = None
    description_html = None
    
    # Target the main description container
    desc_container = soup.select_one('.detailDescription') or soup.select_one('.crmDescription')
    
    if desc_container:
        # Create a deep copy to resolve URLs and clean content
        desc_copy = copy.deepcopy(desc_container)
        
        # Remove the section header (e.g., "Description and Requirements")
        header = desc_copy.select_one('h3.iconDescription') or desc_copy.select_one('h3')
        if header:
            header.decompose()
            
        # Resolve relative URLs for links and images
        for a in desc_copy.find_all('a', href=True):
            a['href'] = urljoin(base_url, a['href'])
        for img in desc_copy.find_all('img', src=True):
            img['src'] = urljoin(base_url, img['src'])
            
        # Extract HTML content (inner HTML) and plain text
        description_html = "".join([str(c) for c in desc_copy.contents]).strip()
        description_text = " ".join(desc_copy.get_text(separator=' ').split())

    # --- Fields (Metadata) Extraction ---
    fields = []
    seen_fields = set()
    
    # Iterate through all fieldSet elements on the page
    for fs in soup.select('.fieldSet'):
        # Requirements state fields should not be obtained from the general description
        if fs.find_parent(class_='detailDescription') or fs.find_parent(class_='crmDescription'):
            continue
            
        label_node = fs.select_one('.fieldSetLabel')
        value_node = fs.select_one('.fieldSetValue')
        
        if label_node and value_node:
            label = label_node.get_text(strip=True).rstrip(':').strip()
            value = " ".join(value_node.get_text(separator=' ').split())
            
            # Skip empty labels/values and deduplicate
            if label and value:
                field_tuple = (label, value)
                if field_tuple not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_tuple)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }