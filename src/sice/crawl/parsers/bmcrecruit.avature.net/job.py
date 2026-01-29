def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract the job title
    # Based on the ground truth (example_job.html), the job title is in the banner
    title_elem = soup.select_one('.banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None

    # Extract the job description section
    description_text = None
    description_html = None
    # The 'detailDescription' class identifies the general description section
    desc_section = soup.select_one('.detailDescription')
    
    if desc_section:
        desc_content = desc_section.select_one('.article__content')
        if desc_content:
            # Resolve relative URLs to absolute in the description HTML
            for tag in desc_content.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            # description_html is the HTML string of the description container
            description_html = str(desc_content)
            # description_text is the plain text version with normalized whitespace
            description_text = " ".join(desc_content.get_text().split())

    # Extract labeled metadata fields
    fields = []
    seen_pairs = set()
    
    # Identify the description section to ensure fields are not obtained from it
    desc_container = soup.select_one('.detailDescription')
    
    # Metadata fields are typically within elements with class 'article__content__view__field'
    all_field_elements = soup.select('.article__content__view__field')
    for field_elem in all_field_elements:
        # Skip if this field element is nested within the general description section
        if desc_container and desc_container in field_elem.parents:
            continue
            
        label_node = field_elem.select_one('.article__content__view__field__label')
        value_node = field_elem.select_one('.article__content__view__field__value')
        
        if label_node and value_node:
            label = label_node.get_text(strip=True)
            value = value_node.get_text(strip=True)
            
            # Skip empty labels or values
            if label and value:
                # Deduplicate identical label/value pairs while preserving on-page order
                pair = (label, value)
                if pair not in seen_pairs:
                    fields.append({'label': label, 'value': value})
                    seen_pairs.add(pair)
                    
    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }