def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    title = None
    # Priority 1: Specific banner title found in the example structure
    banner_title = soup.find('h2', class_='banner__text__title')
    if banner_title:
        title = banner_title.get_text(strip=True)
    
    # Priority 2: OpenGraph title metadata
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
            
    # Priority 3: Standard page title tag, stripped of common suffixes
    if not title:
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text(strip=True)
            for sep in [' - ', ' | ', ' – ']:
                if sep in title:
                    title = title.split(sep)[0]
                    break

    # 2. Extract Fields and Description
    description_text = None
    description_html = None
    fields = []
    seen_fields = set()
    
    # Keywords used to identify fields that likely constitute the main job description
    desc_keywords = {'description', 'requirements', 'responsibilities', 'about the role', 'summary'}
    
    # Locate all field containers based on the identified pattern
    field_divs = soup.find_all('div', class_='article__content__view__field')
    
    desc_parts_text = []
    desc_parts_html = []
    
    for div in field_divs:
        label_elem = div.find('div', class_='article__content__view__field__label')
        value_elem = div.find('div', class_='article__content__view__field__value')
        
        if label_elem and value_elem:
            label = label_elem.get_text(strip=True)
            value_raw_text = value_elem.get_text()
            value_clean_text = value_raw_text.strip()
            
            if not label or not value_clean_text:
                continue
                
            l_lower = label.lower()
            # Check if this field represents the main description rather than short metadata
            if any(kw in l_lower for kw in desc_keywords) and len(value_clean_text) > 100:
                desc_parts_text.append(value_raw_text)
                
                # Extract HTML and resolve relative URLs to absolute using base_url
                inner_html = value_elem.decode_contents()
                inner_soup = BeautifulSoup(inner_html, 'html.parser')
                for tag in inner_soup.find_all(['a', 'img', 'link', 'source']):
                    for attr in ['href', 'src']:
                        if tag.has_attr(attr):
                            tag[attr] = urljoin(base_url, tag[attr])
                desc_parts_html.append(str(inner_soup).strip())
            else:
                # Regular metadata field (Location, Salary, etc.)
                if (label, value_clean_text) not in seen_fields:
                    fields.append({'label': label, 'value': value_clean_text})
                    seen_fields.add((label, value_clean_text))
    
    # Consolidate description parts if multiple were identified
    if desc_parts_text:
        raw_description = "\n\n".join(desc_parts_text)
        # Normalize whitespace by squishing all whitespace sequences into single spaces
        description_text = " ".join(raw_description.split())
        description_html = "\n".join(desc_parts_html)

    return {
        'title': title or None,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }