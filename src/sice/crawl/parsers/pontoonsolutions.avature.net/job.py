def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the specific itemprop or common job title classes
    title_tag = soup.find(attrs={"itemprop": "title"}) or soup.select_one(".pageTitle1, .job-title, h1, h2")
    title = title_tag.get_text(strip=True) if title_tag else None

    # 2. Extract Description (HTML and Text)
    desc_tag = soup.find(attrs={"itemprop": "description"}) or soup.select_one(".jobDetailDescription, .job-description, #job-description")
    
    description_text = None
    description_html = None
    
    if desc_tag:
        # Resolve relative URLs for description HTML using a separate soup instance
        d_soup = BeautifulSoup(str(desc_tag), 'html.parser').find()
        if d_soup:
            for a in d_soup.find_all('a', href=True):
                a['href'] = urljoin(base_url, a['href'])
            for img in d_soup.find_all('img', src=True):
                img['src'] = urljoin(base_url, img['src'])
            
            description_html = str(d_soup)
            # Normalize whitespace in plain text version
            raw_text = d_soup.get_text(separator=' ', strip=True)
            description_text = re.sub(r'\s+', ' ', raw_text).strip()

    # 3. Extract Metadata Fields
    fields = []
    seen_fields = set()
    
    # Use the specific job container to avoid picking up footer/header metadata
    container = soup.select_one(".jobDetail, [itemscope][itemtype*='JobPosting']") or soup
    
    for node in container.find_all(['p', 'div', 'li']):
        # Skip description and title nodes and their children
        if node == desc_tag or node == title_tag:
            continue
        if title_tag and title_tag in node.parents:
            continue
        if desc_tag and desc_tag in node.parents:
            continue
        
        label, value = None, None
        
        # Strategy A: Microdata itemprop attributes
        if node.has_attr('itemprop') and node['itemprop'] not in ['title', 'description']:
            label = node['itemprop']
            # Special handling for common job properties
            if label == 'jobLocation':
                label = 'Location'
            else:
                label = re.sub(r'([a-z])([A-Z])', r'\1 \2', label).capitalize()
            value = node.get_text(strip=True)
        
        # Strategy B: Text-based Label: Value patterns
        if not label or not value:
            # Look for sub-tags that act as labels (e.g. <b>Label:</b> Value)
            label_tag = node.find(['span', 'b', 'strong', 'label'], recursive=False)
            if label_tag:
                tag_text = label_tag.get_text(strip=True)
                if tag_text and (tag_text.endswith(':') or ':' in tag_text):
                    label = tag_text.rstrip(':').strip()
                    full_text = node.get_text(strip=True)
                    if full_text.startswith(tag_text):
                        value = full_text[len(tag_text):].strip().lstrip(':').strip()
            
            # Fallback for plain text "Label: Value"
            if not label:
                text = node.get_text(strip=True)
                if ':' in text and 0 < text.find(':') < 40:
                    parts = text.split(':', 1)
                    label, value = parts[0].strip(), parts[1].strip()

        if label and value and len(label) < 50:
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