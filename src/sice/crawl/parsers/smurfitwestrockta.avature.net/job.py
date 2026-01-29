def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Identify Description Section
    # Look for an article whose header contains "description"
    desc_article = None
    for article in soup.find_all('article'):
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        if header and 'description' in header.get_text().lower():
            desc_article = article
            break

    # 2. Extract Title
    title = None
    # Priority 1: OpenGraph title meta tag
    og_title = soup.find('meta', property='og:title')
    if og_title and og_title.get('content'):
        title = og_title['content'].strip()

    # Priority 2: Main h1 header
    if not title:
        h1 = soup.find('h1')
        if h1:
            h1_text = h1.get_text(strip=True)
            # Remove common suffixes found in job portals
            for suffix in [' Job detail', ' Job Description', ' Job details']:
                if h1_text.endswith(suffix):
                    h1_text = h1_text[:-len(suffix)].strip()
                    break
            title = h1_text

    # 3. Extract Fields
    # Target structured fields with labels and values
    fields = []
    seen_pairs = set()
    field_elements = soup.find_all('div', class_='article__content__view__field')
    
    for element in field_elements:
        # Skip fields that are part of the description section
        if desc_article and desc_article in element.parents:
            continue
            
        label_elem = element.find('div', class_='article__content__view__field__label')
        value_elem = element.find('div', class_='article__content__view__field__value')
        
        if label_elem and value_elem:
            label = label_elem.get_text(strip=True)
            value = value_elem.get_text(strip=True)
            
            if label and value:
                # Deduplicate if the same pair appears multiple times
                if (label, value) not in seen_pairs:
                    fields.append({'label': label, 'value': value})
                    seen_pairs.add((label, value))

    # Priority 3 for Title: If still not found, check extracted fields
    if not title:
        for f in fields:
            if f['label'].lower() in ['job title', 'posting job title', 'position title']:
                title = f['value']
                break

    # Priority 4 for Title: Fallback to the page title tag
    if not title:
        title_tag = soup.find('title')
        if title_tag:
            t_text = title_tag.get_text(strip=True)
            title = t_text.split(' - ')[0].strip() if ' - ' in t_text else t_text

    # 4. Extract Description
    description_text = None
    description_html = None
    
    if desc_article:
        # The actual content is usually inside a content div
        content_container = desc_article.find('div', class_='article__content')
        if content_container:
            # Clone the fragment to resolve relative URLs safely
            desc_soup = BeautifulSoup(str(content_container), 'html.parser')
            
            # Resolve relative URLs to absolute using base_url
            for tag in desc_soup.find_all(True):
                if tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            description_html = str(desc_soup)
            description_text = ' '.join(desc_soup.get_text().split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }