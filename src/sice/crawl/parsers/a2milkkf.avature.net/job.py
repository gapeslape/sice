def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    import re
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Title
    title_tag = soup.select_one('.banner__text__title')
    title = title_tag.get_text(strip=True) if title_tag else None

    # Extract Fields
    fields = []
    seen_fields = set()
    
    # Iterate over all field containers to preserve order
    # Fields are typically in .article__content__view__field and have both a label and a value
    for field_div in soup.select('.article__content__view__field'):
        label_div = field_div.select_one('.article__content__view__field__label')
        value_div = field_div.select_one('.article__content__view__field__value')

        if label_div and value_div:
            label_text = label_div.get_text(strip=True)
            value_text = value_div.get_text(strip=True)

            if label_text and value_text:
                field_pair = (label_text, value_text)
                if field_pair not in seen_fields:
                    fields.append({'label': label_text, 'value': value_text})
                    seen_fields.add(field_pair)

    # Extract Description
    description_text = None
    description_html = None

    # Targeted selector for the main rich-text description block
    # Avature often uses 'tf_replaceFieldVideoTokens' for the main description content
    desc_value_div = soup.select_one('.article__content__view__field.tf_replaceFieldVideoTokens .article__content__view__field__value')

    if desc_value_div:
        # Resolve relative URLs in HTML content
        for tag in desc_value_div.find_all(True):
            if tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])

        # Get HTML content (inner HTML of the value div)
        description_html = desc_value_div.decode_contents()

        # Get plain text content
        raw_text = desc_value_div.get_text(separator=' ', strip=True)
        # Normalize whitespace (collapse multiple spaces/newlines into single space)
        description_text = re.sub(r'\s+', ' ', raw_text).strip()

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }