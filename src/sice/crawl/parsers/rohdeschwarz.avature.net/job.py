def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    import re
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Primary target is the h3 with specific class, fallback to posting-title field or og:title
    title = None
    title_elem = soup.select_one('h3.content__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    if not title:
        title_field = soup.select_one('.view-posting-title .article__content__view__field__value')
        if title_field:
            title = title_field.get_text(strip=True)
            
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')

    # 2. Extract Fields and Description
    fields = []
    description_text = None
    description_html = None
    
    seen_fields = set()
    
    # Heuristics for identifying the main description field vs metadata fields
    # In Avature portals, description is often a field itself.
    desc_label_patterns = [
        re.compile(r'^description$', re.I),
        re.compile(r'^job description$', re.I),
        re.compile(r'^summary$', re.I),
        re.compile(r'^about the (role|job)$', re.I)
    ]

    # Find all labeled fields
    field_elements = soup.select('.article__content__view__field')
    for field in field_elements:
        label_elem = field.select_one('.article__content__view__field__label')
        value_elem = field.select_one('.article__content__view__field__value')
        
        if not label_elem or not value_elem:
            continue
            
        label = label_elem.get_text(strip=True)
        # Preserve internal HTML for description extraction if needed
        value_text = value_elem.get_text(strip=True)
        
        if not label or not value_text:
            continue
            
        # Deduplication
        field_pair = (label, value_text)
        if field_pair in seen_fields:
            continue
        seen_fields.add(field_pair)
        
        # Check if this field is the job title (to avoid duplication in fields)
        if label.lower() == 'posting title' or 'view-posting-title' in field.get('class', []):
            if not title:
                title = value_text
            continue

        # Check if this field is likely the "Description"
        is_description = any(p.match(label) for p in desc_label_patterns) or 'view-posting-description' in field.get('class', [])
        
        if is_description and not description_text:
            description_text = ' '.join(value_elem.get_text().split())
            
            # Prepare HTML version with resolved URLs
            desc_html_node = BeautifulSoup(str(value_elem), 'html.parser').find(class_='article__content__view__field__value')
            if desc_html_node:
                for tag in desc_html_node.find_all(['a', 'img', 'link', 'source']):
                    for attr in ['href', 'src']:
                        if tag.has_attr(attr):
                            tag[attr] = urljoin(base_url, tag[attr])
                description_html = str(desc_html_node)
        else:
            # Metadata fields are usually "short" or specifically labeled in a grid
            # We add it to fields if it's not the main description
            fields.append({'label': label, 'value': value_text})

    # 3. Fallback for Description if not found in fields
    if not description_text:
        # Look for common description containers in this template
        desc_container = soup.select_one('.view-posting-description, [itemprop="description"]')
        if desc_container:
            description_text = ' '.join(desc_container.get_text().split())
            for tag in desc_container.find_all(['a', 'img']):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
            description_html = str(desc_container)
            
    # If still no description, check for specific "long" text sections that aren't metadata grids
    if not description_text:
        # Look for articles that don't have the "inline label" class (metadata grid style)
        for article in soup.select('article.article--details'):
            if 'regular-fields-label--inline' not in article.get('class', []):
                # If it has significant text and hasn't been used as title
                txt = article.get_text(strip=True)
                if len(txt) > 200 and (not title or title not in txt):
                    val_node = article.select_one('.article__content__view__field__value')
                    if val_node:
                        description_text = ' '.join(val_node.get_text().split())
                        for tag in val_node.find_all(['a', 'img']):
                            for attr in ['href', 'src']:
                                if tag.has_attr(attr):
                                    tag[attr] = urljoin(base_url, tag[attr])
                        description_html = str(val_node)
                        break

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }