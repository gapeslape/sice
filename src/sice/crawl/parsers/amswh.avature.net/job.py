def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract job title (specific to the article content, not the page title)
    title = None
    title_elem = soup.select_one('.article__content__view__field.title .article__content__view__field__value')
    if title_elem:
        title = title_elem.get_text(strip=True)

    fields = []
    seen_fields = set()
    description_text = None
    description_html = None

    # Iterate through all field containers to preserve order and extract metadata
    field_divs = soup.select('.article__content__view__field')
    for div in field_divs:
        label_elem = div.select_one('.article__content__view__field__label')
        value_elem = div.select_one('.article__content__view__field__value')
        
        if not value_elem:
            continue
            
        label = label_elem.get_text(strip=True) if label_elem else ""
        
        # Identify the job description based on its label
        if label.lower() == "job description":
            # Resolve relative URLs for links and images within the description
            for tag in value_elem.find_all(True):
                if tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # Normalize whitespace for plain text version
            description_text = " ".join(value_elem.get_text().split())
            # Capture the inner HTML content of the description
            description_html = value_elem.decode_contents().strip()
        else:
            # Process as a metadata field if both label and value are present
            value = " ".join(value_elem.get_text().split())
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add(field_pair)
                    
    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }