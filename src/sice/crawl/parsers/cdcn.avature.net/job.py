def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    
    # Extract job title from the header section defined in the template
    title_elem = soup.find('h2', class_='section__header__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None
    
    fields = []
    seen_fields = set()
    description_parts = []
    
    # Iterate through articles which represent different sections of the job posting
    articles = soup.find_all('article', class_='article--details')
    
    for idx, article in enumerate(articles):
        # Identify the metadata section (usually the first one, or labeled "General information")
        header = article.find(class_='article__header__text__title')
        header_text = header.get_text(strip=True) if header else ""
        is_metadata_section = idx == 0 or "General information" in header_text or "Job Details" in header_text
        
        # Each block of content is wrapped in a field div
        field_divs = article.find_all(class_='article__content__view__field')
        for div in field_divs:
            label_div = div.find(class_='article__content__view__field__label')
            value_div = div.find(class_='article__content__view__field__value')
            
            if not value_div:
                continue
            
            label = None
            if label_div:
                label = label_div.get_text(strip=True)
            else:
                # Handle special cases like "Pay Range" where the label is embedded in a strong tag
                # within the value div rather than a separate label div.
                strong = value_div.find('strong')
                if strong and is_metadata_section:
                    potential_label = strong.get_text(strip=True)
                    # Heuristic to ensure it's a short field label and not a long paragraph
                    if 0 < len(potential_label) < 64:
                        label = potential_label
            
            if label:
                # Clean the value if the label was extracted from within the value div itself
                val_text = value_div.get_text(strip=True)
                if not label_div and label in val_text:
                    val_text = val_text.replace(label, '', 1).strip(': ').strip()
                
                if label and val_text:
                    pair = (label, val_text)
                    if pair not in seen_fields:
                        fields.append({'label': label, 'value': val_text})
                        seen_fields.add(pair)
            else:
                # If no label is found, the content is considered part of the general job description
                if value_div.get_text(strip=True):
                    description_parts.append(value_div)

    # Finalize description content and resolve relative URLs
    if description_parts:
        for part in description_parts:
            for tag in part.find_all(True):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
        
        # Normalize whitespace for the plain text version
        raw_text = "\n".join(part.get_text(separator=' ') for part in description_parts)
        description_text = " ".join(raw_text.split())
        
        # Maintain the HTML structure of the description parts
        description_html = "\n".join(str(part) for part in description_parts)
    else:
        description_text = None
        description_html = None
        
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }