def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract job title (targeting the specific header class from the ground truth)
    title_elem = soup.find('h2', class_='title--11')
    title = title_elem.get_text(strip=True) if title_elem else None

    # Extract metadata fields from the dedicated fields container
    fields = []
    seen_fields = set()
    fields_container = soup.find('article', class_='article__content__fields')
    if fields_container:
        field_divs = fields_container.find_all('div', class_='article__content__view__field')
        for div in field_divs:
            label_elem = div.find('div', class_='article__content__view__field__label')
            value_elem = div.find('div', class_='article__content__view__field__value')
            
            label = label_elem.get_text(strip=True) if label_elem else None
            value = value_elem.get_text(strip=True) if value_elem else None
            
            # Skip empty labels/values and deduplicate
            if label and value:
                if (label, value) not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add((label, value))

    # Extract job description content
    description_text = None
    description_html = None
    desc_section = soup.find('section', class_='section--without--border--top')
    if desc_section:
        desc_content = desc_section.find('div', class_='section__content')
        if desc_content:
            # Resolve relative URLs to absolute within the description fragment
            for tag in desc_content.find_all(['a', 'img']):
                if tag.name == 'a' and tag.get('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.get('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # Normalize whitespace for the plain text version
            raw_text = desc_content.get_text(separator=' ')
            description_text = ' '.join(raw_text.split()) if raw_text else None
            
            # Capture the HTML string (now containing absolute URLs)
            description_html = str(desc_content)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }