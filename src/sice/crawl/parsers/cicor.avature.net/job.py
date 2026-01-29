def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Primary target: The prominent title in the banner
    title = None
    title_elem = soup.select_one('.banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback 1: OpenGraph title (often matches the job title exactly)
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            title = og_title.get('content').strip()
    
    # Fallback 2: Look for a field labeled "Name" which often contains the job title
    if not title:
        for field in soup.select('.article__content__view__field'):
            label_div = field.find(class_='article__content__view__field__label')
            if label_div and 'name' in label_div.get_text().lower():
                value_div = field.find(class_='article__content__view__field__value')
                if value_div:
                    title = value_div.get_text(strip=True)
                    break

    # 2. Extract Description
    description_text = None
    description_html = None
    desc_container = None

    # Try to find the description container
    # Priority 1: Avature-specific class for description/video fields
    desc_container = soup.find('div', class_='tf_replaceFieldVideoTokens')
    if desc_container:
        desc_container = desc_container.find(class_='article__content__view__field__value')

    # Priority 2: Find the article section explicitly labeled "Description"
    if not desc_container:
        for article in soup.find_all('article'):
            header = article.find(class_='article__header__text__title')
            if header and 'description' in header.get_text().lower():
                desc_container = article.find(class_='article__content__view__field__value')
                break

    if desc_container:
        # Create a copy to avoid modifying the original soup for field extraction
        import copy
        desc_copy = copy.copy(desc_container)
        
        # Resolve relative URLs
        for tag in desc_copy.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html = str(desc_copy)
        # Normalize whitespace: join with space and then collapse multiple spaces
        raw_text = desc_copy.get_text(separator=' ')
        description_text = ' '.join(raw_text.split())

    # 3. Extract Metadata Fields
    fields = []
    seen_fields = set()

    for field_div in soup.find_all(class_='article__content__view__field'):
        # Skip if this div is the description container itself (it won't have a label anyway)
        label_div = field_div.find(class_='article__content__view__field__label')
        value_div = field_div.find(class_='article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True)
            # Use separator for value to maintain spacing between elements
            value = ' '.join(value_div.get_text(separator=' ').split())
            
            if label and value:
                # Deduplicate and preserve order
                if (label, value) not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add((label, value))

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }