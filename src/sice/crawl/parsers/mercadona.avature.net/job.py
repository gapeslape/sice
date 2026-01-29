def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')
    
    # Extract Job Title
    title = None
    # Priority 1: Specific structural class for the job title value
    title_field = soup.select_one('.custom--banner-title .article__content__view__field__value')
    if title_field:
        title = title_field.get_text(strip=True)
    
    # Priority 2: OpenGraph title meta tag (usually contains the clean job title)
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip()
    
    # Priority 3: First H1 tag
    if not title:
        h1 = soup.find('h1')
        if h1:
            title = h1.get_text(strip=True)
            
    # Identify Description containers (Heuristics based on common portal patterns)
    desc_containers = []
    
    # 1. Summary/Intro section
    intro = soup.select_one('.custom--description-text')
    if intro:
        desc_containers.append(intro)
        
    # 2. Main content areas (identified by 'main' tag or 'main' class)
    main_elements = soup.find_all(['main', 'div'], class_='main')
    for element in main_elements:
        # Avoid including nested containers already captured
        is_nested = False
        for existing in desc_containers:
            if element in existing.descendants:
                is_nested = True
                break
        if not is_nested and element not in desc_containers:
            desc_containers.append(element)
            
    # Fallback to other common job description containers if nothing found
    if not desc_containers:
        for selector in ['#job-description', '.job-description', '.description', '#description', '.job-details']:
            found = soup.select_one(selector)
            if found and found not in desc_containers:
                desc_containers.append(found)
                break

    # Extract Metadata Fields
    fields = []
    seen_fields = set()
    
    # Find all potential field blocks (labeled metadata)
    all_field_divs = soup.find_all(class_='article__content__view__field')
    for field_div in all_field_divs:
        label_el = field_div.find(class_='article__content__view__field__label')
        value_el = field_div.find(class_='article__content__view__field__value')
        
        if label_el and value_el:
            label = label_el.get_text(strip=True)
            value = value_el.get_text(strip=True)
            
            if label and value:
                # Requirement: fields should never be obtained from the general description
                is_in_desc = False
                current = field_div.parent
                while current:
                    if current in desc_containers:
                        is_in_desc = True
                        break
                    current = current.parent
                
                if not is_in_desc:
                    # Deduplicate and preserve order
                    if (label, value) not in seen_fields:
                        fields.append({'label': label, 'value': value})
                        seen_fields.add((label, value))

    # Construct Description HTML and resolve relative URLs
    desc_html_parts = []
    desc_text_parts = []
    
    for container in desc_containers:
        # Resolve relative URLs for links and images within the description
        for tag in container.find_all(['a', 'img']):
            if tag.name == 'a' and tag.get('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.name == 'img' and tag.get('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        desc_html_parts.append(str(container))
        desc_text_parts.append(container.get_text(separator=' '))
        
    description_html = "\n".join(desc_html_parts) if desc_html_parts else None
    
    # Construct normalized Description Text
    full_text = " ".join(desc_text_parts)
    description_text = " ".join(full_text.split()) if full_text.strip() else None
    
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }