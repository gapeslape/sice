def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract job title (target the specific job title, not the general page title)
    title = None
    # Priority 1: Banner title (common in Avature portals)
    banner_el = soup.select_one('.banner__text__title')
    if banner_el:
        title = banner_el.get_text(strip=True)
    
    # Priority 2: OpenGraph title meta tag
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip()

    # 2. Extract fields and description parts
    fields = []
    desc_html_parts = []
    desc_text_parts = []
    seen_fields = set()
    
    # Labels that typically define the main job description sections
    desc_labels = {
        'job description', 'job requirements', 'description', 'requirements', 
        'responsibilities', 'about the company', 'about us', 'additional information',
        'essential functions', 'preferred qualifications', 'qualifications', 'benefits'
    }
    
    # Avature portals structure data in field containers
    field_divs = soup.select('.article__content__view__field')
    for div in field_divs:
        label_el = div.select_one('.article__content__view__field__label')
        value_el = div.select_one('.article__content__view__field__value')
        
        if not label_el or not value_el:
            continue
            
        label_text = label_el.get_text(strip=True).rstrip(':').strip()
        if not label_text:
            continue
        
        # Priority 3: Use 'Name' or 'Job Title' field as title fallback if still missing
        if not title and label_text.lower() in ('name', 'job title'):
            title = value_el.get_text(strip=True)
        
        val_text_raw = value_el.get_text(strip=True)
        # Identify if this field belongs to the description or metadata
        is_desc_field = any(kw in label_text.lower() for kw in desc_labels) or len(val_text_raw) > 400
        
        if is_desc_field:
            # Resolve relative URLs to absolute in the HTML version
            for tag in value_el.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # Extract inner content
            h_content = "".join([str(c) for c in value_el.contents]).strip()
            t_content = value_el.get_text(separator=' ', strip=True)
            if h_content:
                desc_html_parts.append(h_content)
                desc_text_parts.append(t_content)
        else:
            # Labeled metadata field (short descriptions like location, ref #, date)
            val_text = value_el.get_text(strip=True)
            if val_text:
                # Deduplicate label/value pairs and preserve order
                field_key = (label_text, val_text)
                if field_key not in seen_fields:
                    fields.append({'label': label_text, 'value': val_text})
                    seen_fields.add(field_key)

    # Combine description parts
    description_html = "\n".join(desc_html_parts) if desc_html_parts else None
    description_text = " ".join(desc_text_parts) if desc_text_parts else None
    if description_text:
        # Normalize whitespace
        description_text = re.sub(r'\s+', ' ', description_text).strip()

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }