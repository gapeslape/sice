def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Title
    title = None
    title_elem = soup.find('h2', class_='banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    if not title:
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            title = meta_title.get('content')
    if not title:
        title_tag = soup.find('title')
        if title_tag:
            full_title = title_tag.get_text(strip=True)
            # Handle common patterns like "Job Title - Company"
            title = full_title.split(' - ')[0] if ' - ' in full_title else full_title

    # Extract Fields and Description
    fields = []
    desc_texts = []
    desc_htmls = []
    seen_fields = set()

    articles = soup.find_all('article', class_='article--details')
    for article in articles:
        header = article.find(class_=re.compile(r'title|header'))
        header_text = header.get_text(strip=True) if header else ""
        
        # Determine if this section is the job description
        is_description = bool(re.search(r'description', header_text, re.IGNORECASE))
        
        content_div = article.find(class_=re.compile(r'content|view'))
        if not content_div:
            continue

        if is_description:
            # Extract plain text and normalize whitespace
            raw_text = content_div.get_text(separator=' ')
            if raw_text:
                normalized = ' '.join(raw_text.split())
                if normalized:
                    desc_texts.append(normalized)
            
            # Extract HTML and resolve relative URLs
            for tag in content_div.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            desc_htmls.append(str(content_div))
        else:
            # Extract labeled metadata fields
            field_divs = content_div.find_all(class_=re.compile(r'field|item'))
            for f_div in field_divs:
                label_elem = f_div.find(class_=re.compile(r'label'))
                value_elem = f_div.find(class_=re.compile(r'value'))
                
                if label_elem and value_elem:
                    l_text = label_elem.get_text(strip=True)
                    v_text = value_elem.get_text(strip=True)
                    
                    if l_text and v_text:
                        pair = (l_text, v_text)
                        if pair not in seen_fields:
                            fields.append({'label': l_text, 'value': v_text})
                            seen_fields.add(pair)

    description_text = ' '.join(desc_texts) if desc_texts else None
    description_html = '\n'.join(desc_htmls) if desc_htmls else None

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }
