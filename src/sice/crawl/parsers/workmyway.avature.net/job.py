def parse_job_page(html, base_url):
    import re
    from urllib.parse import urljoin
    from bs4 import BeautifulSoup

    if not html:
        return {
            "title": None,
            "description_text": None,
            "description_html": None,
            "fields": []
        }

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Prioritize the specific job title element in the banner section
    title = None
    title_elem = soup.select_one('.banner__text__title, .banner__text h2, .banner--scroll__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to og:title or h1 if the specific selector fails or is too generic
    if not title or title.lower() in ['talent solutions', 'home', 'job details']:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
        if not title or title.lower() in ['talent solutions', 'home']:
            h1 = soup.find('h1')
            if h1:
                title = h1.get_text(strip=True)

    # 2. Extract Description (HTML and Text)
    # The description is typically contained within 'job-advertisement' classes in this template
    desc_containers = soup.find_all(class_='job-advertisement')
    
    description_html = None
    description_text = None
    
    if desc_containers:
        html_parts = []
        text_parts = []
        
        for container in desc_containers:
            # Resolve relative URLs to absolute using the base_url
            for tag in container.find_all(['a', 'img']):
                if tag.name == 'a' and tag.get('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.name == 'img' and tag.get('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # Extract content from the value container if available, else the container itself
            val_container = container.find(class_='article__content__view__field__value') or container
            html_parts.append(str(val_container))
            text_parts.append(val_container.get_text(separator=' ', strip=True))
        
        description_html = "\n".join(html_parts)
        # Normalize whitespace
        description_text = re.sub(r'\s+', ' ', " ".join(text_parts)).strip()

    # 3. Extract Fields
    fields = []
    seen_pairs = set()
    
    # Locate all field elements based on the common article view field pattern
    field_elements = soup.find_all('div', class_='article__content__view__field')
    for feat in field_elements:
        label = None
        label_elem = feat.find(class_='article__content__view__field__label')
        
        if label_elem:
            label = label_elem.get_text(strip=True)
        else:
            # Map specific classes to labels when an explicit label element is missing
            classes = feat.get('class', [])
            if 'list-item-location' in classes: label = 'Location'
            elif 'list-item-employer' in classes: label = 'Employer'
            elif 'list-item-contractType' in classes: label = 'Contract type'
            elif 'list-item-experienceLevel' in classes: label = 'Experience level'
            elif 'list-item-workLocation' in classes: label = 'Work Location'
            elif 'list-item-deadline' in classes: label = 'Deadline'

        if label:
            val_elem = feat.find(class_='article__content__view__field__value')
            if val_elem:
                # Join multi-line values or list items with a comma
                value = val_elem.get_text(separator=', ', strip=True)
                
                if not label or not value:
                    continue
                
                # Deduplicate and skip long blocks that are part of the main description
                if len(value) < 300 and (label, value) not in seen_pairs:
                    fields.append({"label": label, "value": value})
                    seen_pairs.add((label, value))

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }