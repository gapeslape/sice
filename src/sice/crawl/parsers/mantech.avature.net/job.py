def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # Title extraction
    title = None
    # Prioritize the banner title as it is the most specific job title in the ground truth
    title_elem = soup.select_one('.banner__text__title') or soup.select_one('.job-title, h1')
    if title_elem:
        title = title_elem.get_text(strip=True)
    else:
        # Fallback to OpenGraph meta tag if no visible title is found
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')

    # Metadata fields extraction
    fields = []
    seen_fields = set()
    # Targets specific label/value pairs as seen in the example structure
    for field_div in soup.select('.article__content__view__field'):
        label_div = field_div.select_one('.article__content__view__field__label')
        value_div = field_div.select_one('.article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True).rstrip(':').strip()
            # Use space separator to prevent words from merging and normalize internal whitespace
            value = value_div.get_text(separator=' ', strip=True)
            value = ' '.join(value.split())
            
            if label and value:
                # Deduplicate based on label and value pair
                if (label, value) not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add((label, value))

    # Job description extraction
    description_text = None
    description_html = None
    
    desc_container = None
    articles = soup.find_all('article', class_='article--details')
    for article in articles:
        # Identify the description section by checking headers for keywords
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        if header and any(kw in header.get_text() for kw in ['Description', 'Requirements', 'Responsibilities']):
            desc_container = article.select_one('.article__content')
            break
            
    # Fallback to the second article--details if specific headers were not found
    if not desc_container and len(articles) > 1:
        desc_container = articles[1].select_one('.article__content')
    elif not desc_container and len(articles) == 1:
        desc_container = articles[0].select_one('.article__content')

    if desc_container:
        # Process HTML version: create a copy to resolve relative URLs to absolute
        desc_copy = copy.copy(desc_container)
        for tag in desc_copy.find_all(['a', 'img', 'link', 'area']):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        description_html = str(desc_copy)
        
        # Process Text version: normalize all whitespace including newlines
        text_content = desc_container.get_text(separator=' ', strip=True)
        description_text = ' '.join(text_content.split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }