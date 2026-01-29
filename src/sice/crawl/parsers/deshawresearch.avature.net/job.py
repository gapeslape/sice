def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re
    import copy

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Title
    title = None
    title_elem = soup.select_one('.pageHeading')
    if title_elem:
        title = title_elem.get_text(strip=True)
        # Remove "Application for " prefix often found in Avature registration pages
        title = re.sub(r'^Application for\s+', '', title, flags=re.IGNORECASE)
    
    # 2. Extract Description Section
    description_text = None
    description_html = None
    
    # In Avature, the description is typically in .article__content or .pageSubHeading.
    # We target .article__content but must be careful to exclude the application form.
    article_content = soup.select_one('.article__content')
    if article_content:
        # Work on a copy to avoid modifying the original soup
        desc_node = copy.copy(article_content)
        
        # Remove form and title elements from the description section
        for form in desc_node.find_all('form'):
            form.decompose()
        for heading in desc_node.find_all(['h1', 'h2', 'h3']):
            if 'pageHeading' in heading.get('class', []):
                heading.decompose()
        
        # Resolve relative URLs to absolute in the description HTML
        for tag in desc_node.find_all(['a', 'img', 'link']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
            elif tag.name == 'link' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
        
        # Extract HTML and normalize text whitespace
        description_html = str(desc_node).strip()
        description_text = ' '.join(desc_node.get_text().split())
    
    # Fallback for description if article_content was empty or missing
    if not description_text:
        sub_heading = soup.select_one('.pageSubHeading')
        if sub_heading:
            description_text = ' '.join(sub_heading.get_text().split())
            # Simple absolute URL resolution for fallback
            sub_copy = copy.copy(sub_heading)
            for a in sub_copy.find_all('a', href=True):
                a['href'] = urljoin(base_url, a['href'])
            description_html = str(sub_copy).strip()

    # 3. Extract Fields (Metadata)
    # We look for labeled metadata outside the main description and forms.
    fields = []
    
    # Common patterns for job metadata fields (label-value pairs)
    # Exclude areas known to be description or form to satisfy requirements.
    search_area = copy.copy(soup)
    for exclude in search_area.select('.article__content, form, footer, header, script, style'):
        exclude.decompose()
        
    # Check for dt/dd pairs
    for dl in search_area.find_all('dl'):
        for dt, dd in zip(dl.find_all('dt'), dl.find_all('dd')):
            lbl = dt.get_text(strip=True).rstrip(':')
            val = dd.get_text(strip=True)
            if lbl and val:
                fields.append({'label': lbl, 'value': val})
                
    # Check for table rows with 2 columns
    for tr in search_area.find_all('tr'):
        tds = tr.find_all('td')
        if len(tds) == 2:
            lbl = tds[0].get_text(strip=True).rstrip(':')
            val = tds[1].get_text(strip=True)
            if lbl and val and len(lbl) < 50: # Heuristic to ensure it's a label
                fields.append({'label': lbl, 'value': val})

    # Check for common div/span patterns (e.g., .fieldLabel / .fieldValue)
    for field_div in soup.select('.job-field, .metadata-field'):
        # Only extract if not in a form or description
        if field_div.find_parents(['form', '.article__content']):
            continue
        lbl_node = field_div.select_one('.fieldLabel, .label')
        val_node = field_div.select_one('.fieldValue, .value')
        if lbl_node and val_node:
            lbl = lbl_node.get_text(strip=True).rstrip(':')
            val = val_node.get_text(strip=True)
            if lbl and val:
                fields.append({'label': lbl, 'value': val})

    # Deduplicate fields while preserving order
    seen = set()
    unique_fields = []
    for f in fields:
        if (f['label'], f['value']) not in seen:
            unique_fields.append(f)
            seen.add((f['label'], f['value']))
            
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': unique_fields
    }