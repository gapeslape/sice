def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    title = None
    # Prioritize specific job title elements in the main content area
    title_elem = soup.select_one('.section__header__text .title, .section__header__text h2, .article__header__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to OpenGraph title which usually contains the job title in these portals
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title['content'].strip()

    # 2. Identify Description Section
    # Avature portals typically use 'section--without--border--top' for the description
    desc_container = soup.select_one('.section--without--border--top, .jobDetailDescription, .article--details.description')
    
    description_text = None
    description_html = None
    
    if desc_container:
        # Normalize whitespace for plain text version
        raw_text = desc_container.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())
        
        # Resolve relative URLs in a clean clone of the description HTML
        desc_copy = BeautifulSoup(str(desc_container), 'html.parser')
        cloned_node = desc_copy.find(True)
        if cloned_node:
            for tag in cloned_node.find_all(True):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        val = tag[attr]
                        if isinstance(val, str):
                            tag[attr] = urljoin(base_url, val)
            description_html = str(cloned_node)

    # 3. Extract Labeled Fields
    fields = []
    # Identify containers for metadata fields (distinct from description)
    field_containers = soup.select('.article__content__fields, .article--details:not(.description)')
    if not field_containers:
        field_containers = [soup]

    seen_elems = set()
    for container in field_containers:
        # Skip containers that are part of the description
        if desc_container and (container == desc_container or desc_container in container.parents):
            continue
            
        for elem in container.select('.article__content__view__field'):
            if elem in seen_elems:
                continue
            seen_elems.add(elem)
            
            # Ensure the field itself is not inside the description section
            if desc_container and desc_container in elem.parents:
                continue
                
            label_elem = elem.select_one('.article__content__view__field__label')
            value_elem = elem.select_one('.article__content__view__field__value')
            
            label = label_elem.get_text(strip=True) if label_elem else None
            value = value_elem.get_text(strip=True) if value_elem else None
            
            if label and value:
                fields.append({'label': label, 'value': value})

    # Deduplicate fields while preserving on-page order
    deduped_fields = []
    seen_pairs = set()
    for f in fields:
        pair = (f['label'], f['value'])
        if pair not in seen_pairs:
            deduped_fields.append(f)
            seen_pairs.add(pair)
            
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': deduped_fields
    }