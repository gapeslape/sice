def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Primary target based on ground truth: h2 with class banner__text__title
    title = None
    title_elem = soup.select_one('.banner__text__title')
    if not title_elem:
        # Fallback to any h1/h2 that contains 'title' in its class
        title_elem = soup.find(['h2', 'h1'], class_=lambda x: x and 'title' in x.lower())
    if not title_elem:
        # Final fallback to the first h2 found if no class matches
        title_elem = soup.find('h2')
    
    if title_elem:
        title = title_elem.get_text(strip=True)

    # 2. Identify Description Section
    # Based on ground truth, the description is in a div with id="section1__content"
    # or inside a section labeled "Description & Requirements"
    desc_section = soup.find(id='section1__content')
    if not desc_section:
        for s in soup.find_all(['article', 'details', 'section', 'div']):
            hdr = s.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'summary'])
            if hdr and 'description' in hdr.get_text().lower():
                # Prefer the content-specific child if it exists
                desc_section = s.find(class_='article__content') or s
                break
    
    description_text = None
    description_html = None
    
    if desc_section:
        # Create a deep copy to resolve URLs without modifying the original soup
        desc_copy = copy.deepcopy(desc_section)
        
        # Resolve relative URLs to absolute
        for tag in desc_copy.find_all(['a', 'img', 'source']):
            for attr in ['href', 'src', 'srcset']:
                if tag.has_attr(attr):
                    if attr == 'srcset':
                        # Handle comma-separated srcset URLs
                        parts = []
                        for part in tag[attr].split(','):
                            subparts = part.strip().split()
                            if subparts:
                                subparts[0] = urljoin(base_url, subparts[0])
                                parts.append(' '.join(subparts))
                        tag[attr] = ', '.join(parts)
                    else:
                        tag[attr] = urljoin(base_url, tag[attr])
        
        description_html = str(desc_copy)
        # Extract text and normalize whitespace
        raw_text = desc_copy.get_text(separator=' ', strip=True)
        description_text = ' '.join(raw_text.split())

    # 3. Extract Metadata Fields
    # Ground truth pattern: elements with class 'article__content__view__field'
    # must contain 'article__content__view__field__label' and 'article__content__view__field__value'
    fields = []
    seen_pairs = set()
    field_nodes = soup.find_all(class_='article__content__view__field')
    
    for node in field_nodes:
        # Rule: Fields should never be obtained from the general description section
        if desc_section:
            is_in_desc = False
            for parent in node.parents:
                if parent == desc_section:
                    is_in_desc = True
                    break
            if is_in_desc:
                continue
        
        label_node = node.find(class_='article__content__view__field__label')
        value_node = node.find(class_='article__content__view__field__value')
        
        if label_node and value_node:
            lbl = label_node.get_text(strip=True)
            val = value_node.get_text(strip=True)
            
            # Skip empty labels/values and deduplicate
            if lbl and val:
                if (lbl, val) not in seen_pairs:
                    fields.append({'label': lbl, 'value': val})
                    seen_pairs.add((lbl, val))
                    
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }