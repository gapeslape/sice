def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract job title
    title = None
    title_elem = soup.select_one('[itemprop="title"]')
    if not title_elem:
        # Fallback to general title class if itemprop is missing
        title_elem = soup.select_one('.registerTitle')
    if title_elem:
        title = title_elem.get_text(strip=True)

    # 2. Extract description (HTML and Text)
    desc_html_parts = []
    desc_text_parts = []
    
    # Track elements already included in description to avoid duplicates and 
    # to ensure fields are not extracted from description later.
    desc_elements_seen = set()
    
    # Find description containers based on ground truth itemprop and fallback classes
    desc_containers = soup.select('[itemprop="description"]')
    if not desc_containers:
        desc_containers = soup.select('.jobDetailDescription')
        
    for container in desc_containers:
        # Resolve relative URLs to absolute in-place for the HTML representation
        for tag in container.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        # Capture preceding headers (h1-h6) which are often part of the section 
        # but reside outside the itemprop div in some layouts (like example_job.html).
        prev = container.find_previous_sibling()
        if prev and prev.name and prev.name.lower() in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            if id(prev) not in desc_elements_seen:
                desc_html_parts.append(str(prev))
                desc_text_parts.append(prev.get_text(strip=True))
                desc_elements_seen.add(id(prev))
                
        if id(container) not in desc_elements_seen:
            desc_html_parts.append(str(container))
            desc_text_parts.append(container.get_text(separator=' ', strip=True))
            desc_elements_seen.add(id(container))

    description_html = "\n".join(desc_html_parts) if desc_html_parts else None
    
    # Normalize whitespace for plain text version of description
    combined_text = " ".join(desc_text_parts)
    description_text = " ".join(combined_text.split()) if combined_text.strip() else None

    # 3. Extract labeled metadata fields
    fields = []
    seen_pairs = set()

    # Pattern: Structured field containers (Label-Value pairs) common in Avature portals
    field_selectors = [
        '.article__content__view__field',
        '.fieldSet',
        '.field',
        '.job-field'
    ]
    
    for selector in field_selectors:
        for f_div in soup.select(selector):
            if id(f_div) in desc_elements_seen:
                continue
                
            l_node = f_div.select_one('.article__content__view__field__label, .fieldSetLabel, .label, .job-field-label')
            v_node = f_div.select_one('.article__content__view__field__value, .fieldSetValue, .value, .job-field-value')
            
            if l_node and v_node:
                l_txt = l_node.get_text(strip=True).rstrip(':').strip()
                v_txt = " ".join(v_node.get_text().split()).strip()
                if l_txt and v_txt and (l_txt, v_txt) not in seen_pairs:
                    fields.append({"label": l_txt, "value": v_txt})
                    seen_pairs.add((l_txt, v_txt))

    # Pattern: "Label: Value" within generic tags (if structured fields are missing)
    if not fields:
        for container in soup.find_all(['p', 'div', 'li', 'span']):
            # Ensure not inside description and not already processed
            if id(container) in desc_elements_seen:
                continue
            if any(id(p) in desc_elements_seen for p in container.parents):
                continue
                
            label_tag = container.find(['strong', 'b'], recursive=False)
            if label_tag:
                l_txt = label_tag.get_text(strip=True).rstrip(':').strip()
                # Heuristic: labels are typically short
                if 0 < len(l_txt) < 50:
                    full_txt = container.get_text(separator=' ', strip=True)
                    tag_txt = label_tag.get_text(strip=True)
                    if full_txt.startswith(tag_txt):
                        v_txt = full_txt[len(tag_txt):].strip().lstrip(':').strip()
                        # Ensure value is not empty and not too long for a metadata field
                        if v_txt and len(v_txt) < 500 and (l_txt, v_txt) not in seen_pairs:
                            fields.append({"label": l_txt, "value": v_txt})
                            seen_pairs.add((l_txt, v_txt))

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }