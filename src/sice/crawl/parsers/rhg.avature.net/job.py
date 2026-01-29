def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')
    
    # Extract Title: Target the specific job title header within the main section
    title = None
    title_elem = soup.find('h2', class_='section__header__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    if not title:
        # Fallback to OpenGraph title if the header is missing
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip() or None

    # Extract Fields: Preserve order, deduplicate, and skip empty label/values
    fields = []
    seen_fields = set()
    # Find all containers that look like labeled metadata fields
    for field_div in soup.find_all('div', class_='article__content__view__field'):
        label_div = field_div.find('div', class_='article__content__view__field__label')
        value_div = field_div.find('div', class_='article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True)
            value = value_div.get_text(strip=True)
            
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_pair)

    # Extract Description: Find the specific article containing "Job Description"
    description_text = None
    description_html = None
    
    # Iterate through articles to find the one labeled as "Job Description"
    for article in soup.find_all('article', class_='article--details'):
        header = article.find(['h3', 'h2', 'h4'], class_='article__header__text__title')
        header_text = header.get_text() if header else ""
        
        if 'Job Description' in header_text:
            desc_value_div = article.find('div', class_='article__content__view__field__value')
            if desc_value_div:
                # Plain text version: normalize whitespace
                raw_text = desc_value_div.get_text(separator=' ')
                description_text = ' '.join(raw_text.split())
                
                # HTML version: resolve relative URLs to absolute
                desc_soup_copy = copy.deepcopy(desc_value_div)
                for tag in desc_soup_copy.find_all(True):
                    if tag.has_attr('href'):
                        tag['href'] = urljoin(base_url, tag['href'])
                    if tag.has_attr('src'):
                        tag['src'] = urljoin(base_url, tag['src'])
                
                # Return the inner HTML of the description container
                description_html = "".join([str(c) for c in desc_soup_copy.contents]).strip()
                break

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }