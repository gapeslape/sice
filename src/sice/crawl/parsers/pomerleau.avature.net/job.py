def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    if not html:
        return {
            'title': None,
            'description_text': None,
            'description_html': None,
            'fields': []
        }

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Job Title
    # Priority: on-page header identified in example_job.html
    title_elem = soup.find('h2', class_='banner__text__title')
    if not title_elem:
        # Fallback to main content header, avoiding page <title>
        title_elem = soup.find('h1') or soup.select_one('.job-title')
    
    title = title_elem.get_text(strip=True) if title_elem else None

    # 2. Identify the Job Description Section
    # Based on the structure in example_job.html
    desc_section = None
    for article in soup.find_all(['article', 'section']):
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        if header and 'job description' in header.get_text().lower():
            desc_section = article
            break
            
    # 3. Extract Labeled Metadata Fields
    fields = []
    seen = set()
    
    # Target structured field containers based on example_job.html
    field_containers = soup.find_all(class_='article__content__view__field')
    for container in field_containers:
        # Defensive check
        if not container:
            continue
            
        # Ensure field is not inside the description section
        is_in_desc = False
        if desc_section:
            curr = container
            while curr:
                if curr == desc_section:
                    is_in_desc = True
                    break
                curr = curr.parent
        
        if is_in_desc:
            continue
            
        label_node = container.find(class_='article__content__view__field__label')
        value_node = container.find(class_='article__content__view__field__value')
        
        if label_node and value_node:
            label = label_node.get_text(strip=True)
            # Use separator to preserve spacing between nested elements (e.g. <span> or <li>)
            value = value_node.get_text(separator=' ', strip=True)
            
            if label and value:
                pair = (label, value)
                if pair not in seen:
                    fields.append({'label': label, 'value': value})
                    seen.add(pair)

    # 4. Extract Description (Text and HTML)
    description_text = None
    description_html = None
    
    if desc_section:
        # Target the content view within the description article
        content_view = desc_section.find(class_='article__content__view') or desc_section
        
        # Plain text version (normalized whitespace)
        raw_text = content_view.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())
        
        # HTML version with resolved relative URLs
        desc_soup_copy = copy.copy(content_view)
        for tag in desc_soup_copy.find_all(True):
            if tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
                
        description_html = str(desc_soup_copy)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }