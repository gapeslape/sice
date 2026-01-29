def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeting the specific div structure for the title as seen in the example
    title = None
    title_elem = soup.find('div', class_='article__content__view__field__value--font')
    if title_elem:
        title_val = title_elem.find('div', class_='article__content__view__field__value')
        if title_val:
            title = title_val.get_text(strip=True)
    
    # Fallback to Open Graph title if not found in body
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')

    # 2. Extract Metadata Fields
    # Fields are labeled pairs (e.g., Location, Business Area, Ref #)
    fields = []
    seen_fields = set()
    
    # Identify the description article to avoid extracting fields from within it
    desc_article = None
    for article in soup.find_all('article'):
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        if header and 'description' in header.get_text().lower():
            desc_article = article
            break

    # Collect all labeled fields that are not part of the main description section
    for field_div in soup.find_all('div', class_='article__content__view__field'):
        # Skip fields inside the description section per requirement
        if desc_article and field_div.find_parent('article') == desc_article:
            continue
            
        label_div = field_div.find('div', class_='article__content__view__field__label')
        value_div = field_div.find('div', class_='article__content__view__field__value')
        
        if label_div and value_div:
            label = label_div.get_text(strip=True)
            value = value_div.get_text(strip=True)
            
            if label and value:
                pair = (label, value)
                if pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(pair)

    # 3. Extract Job Description (Text and HTML)
    description_text = None
    description_html = None
    
    target_node = None
    if desc_article:
        # Prefer the content container within the description article
        target_node = desc_article.find('div', class_='article__content') or desc_article
    else:
        # Fallback to the rich-text field if no explicit description header is found
        rich_text = soup.find('div', class_='field--rich-text')
        if rich_text:
            target_node = rich_text.find('div', class_='article__content__view__field__value') or rich_text

    if target_node:
        # Use a clone to safely modify tags (resolving URLs and removing scripts)
        clone = copy.deepcopy(target_node)
        
        # Resolve relative URLs to absolute
        if base_url:
            for tag in clone.find_all(['a', 'img']):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
        
        # Strip script tags for a cleaner HTML/Text output
        for s in clone.find_all('script'):
            s.decompose()
            
        # Extract HTML content
        html_content = clone.decode_contents().strip()
        description_html = html_content if html_content else None
        
        # Extract and normalize text content (handles multiple spaces and newlines)
        text_content = ' '.join(clone.get_text(separator=' ').split())
        description_text = text_content if text_content else None

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }