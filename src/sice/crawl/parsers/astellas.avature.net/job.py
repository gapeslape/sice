def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Title
    title = None
    # Prioritize the banner title as it's the most prominent job title on the page
    banner_title = soup.select_one('h2.banner__text__title')
    if banner_title:
        title = " ".join(banner_title.get_text().split()).strip()
    
    # Fallback: Look for a field explicitly labeled as 'Title'
    if not title:
        for field_el in soup.select('.article__content__view__field'):
            label_el = field_el.select_one('.article__content__view__field__label')
            value_el = field_el.select_one('.article__content__view__field__value')
            if label_el and value_el:
                label_text = label_el.get_text().lower()
                if 'title' in label_text:
                    title = " ".join(value_el.get_text().split()).strip()
                    break
    
    # Final fallback: meta tags
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip()

    # 2. Extract Fields
    fields = []
    seen_fields = set()
    field_elements = soup.select('.article__content__view__field')
    for field_el in field_elements:
        label_el = field_el.select_one('.article__content__view__field__label')
        value_el = field_el.select_one('.article__content__view__field__value')
        
        # Only include fields with both a label and a value
        if label_el and value_el:
            label = " ".join(label_el.get_text().split()).strip()
            value = " ".join(value_el.get_text().split()).strip()
            
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_pair)

    # 3. Extract Description
    description_text = None
    description_html = None
    
    # Identify the section containing the job description
    articles = soup.select('article.article--details')
    description_article = None
    for article in articles:
        header = article.select_one('.article__header__text__title')
        if header and 'description' in header.get_text().lower():
            description_article = article
            break
            
    if description_article:
        desc_value_el = description_article.select_one('.article__content__view__field__value')
        if desc_value_el:
            # Normalize plain text version
            description_text = " ".join(desc_value_el.get_text().split()).strip()
            
            # Resolve relative URLs for HTML version
            for tag in desc_value_el.find_all(True):
                if tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # Extract inner HTML content
            description_html = "".join(str(c) for c in desc_value_el.contents).strip()

    return {
        'title': title if title else None,
        'description_text': description_text if description_text else None,
        'description_html': description_html if description_html else None,
        'fields': fields
    }