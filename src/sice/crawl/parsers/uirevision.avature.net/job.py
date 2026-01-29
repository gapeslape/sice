def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Primary source is the banner title as seen in the example ground truth
    title = None
    title_elem = soup.select_one('.banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Defensive fallbacks if banner title is not found
    if not title:
        meta_title = soup.select_one('meta[property="og:title"]')
        if meta_title:
            title = meta_title.get('content', '').strip()
    
    if not title:
        # Look for headers that are likely the job title (avoiding logos)
        for h in soup.find_all(['h1', 'h2']):
            classes = h.get('class', [])
            if any('logo' in str(c).lower() for c in classes):
                continue
            text = h.get_text(strip=True)
            if text:
                title = text
                break

    # 2. Extract Description
    description_text = None
    description_html = None
    
    desc_elem = soup.select_one('[itemprop="description"]') or soup.select_one('.article__content--rich-text')
    if desc_elem:
        # Plain text version with normalized whitespace
        raw_text = desc_elem.get_text(separator=' ')
        description_text = re.sub(r'\s+', ' ', raw_text).strip()
        
        # HTML version with resolved relative URLs
        desc_copy = copy.copy(desc_elem)
        for tag in desc_copy.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        # Return the inner HTML of the description container
        description_html = desc_copy.decode_contents().strip()

    # 3. Extract Fields
    fields = []
    seen_fields = set()
    
    # According to example_job.html, fields are in .paragraph blocks with <strong> labels
    for p in soup.select('.paragraph'):
        label_elem = p.find('strong')
        if label_elem:
            label = label_elem.get_text(strip=True).rstrip(':').strip()
            
            # Get full text and remove the label portion to extract the value
            # Using separator=' ' to avoid merging text from adjacent spans
            p_text = p.get_text(separator=' ', strip=True)
            label_text = label_elem.get_text(separator=' ', strip=True)
            
            value = p_text.replace(label_text, '', 1).strip()
            # Remove any leading colons or whitespace that might remain
            value = re.sub(r'^[:\s]+', '', value).strip()
            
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