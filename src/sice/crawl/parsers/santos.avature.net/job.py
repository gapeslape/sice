def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeted based on the banner structure in the example ground truth
    title = None
    title_elem = soup.find('h2', class_='banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to general h1 if specific banner title is missing
    if not title:
        title_elem = soup.find('h1')
        if title_elem:
            title = title_elem.get_text(strip=True)

    # 2. Extract Metadata Fields
    # Preserves order, deduplicates, and skips empty pairs
    fields = []
    seen_fields = set()
    field_divs = soup.find_all('div', class_='article__content__view__field')
    for field_div in field_divs:
        label_node = field_div.find('div', class_='article__content__view__field__label')
        value_node = field_div.find('div', class_='article__content__view__field__value')
        
        if label_node and value_node:
            label = label_node.get_text(strip=True).rstrip(':').strip()
            value = value_node.get_text(strip=True)
            
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_pair)

    # 3. Extract Job Description (Text and HTML)
    description_html = None
    description_text = None
    
    # In this template, the description is usually in an <article> with class 'article--details'
    # that does NOT contain labeled metadata fields.
    articles = soup.find_all('article', class_='article--details')
    for article in articles:
        # Skip sections that are clearly metadata lists
        if article.find('div', class_='article__content__view__field'):
            continue
            
        content_container = article.find('div', class_='article__content')
        if content_container:
            # Resolve relative URLs for links and images
            for tag in content_container.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            description_html = str(content_container)
            # Normalize whitespace for plain text
            description_text = ' '.join(content_container.get_text().split())
            break

    # Fallback for description if not found in specific article blocks
    if not description_html:
        fallback = soup.find(attrs={"itemprop": "description"}) or \
                   soup.find('div', class_='job-description') or \
                   soup.find('div', id='job-description')
        if fallback:
            for tag in fallback.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            description_html = str(fallback)
            description_text = ' '.join(fallback.get_text().split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }