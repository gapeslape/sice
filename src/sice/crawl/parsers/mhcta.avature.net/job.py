def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # The job title is typically found in the banner section
    title = None
    title_el = soup.select_one('.banner__text__title')
    if title_el:
        title = title_el.get_text(strip=True)
    
    # Fallback to the 'Job Title' field if banner is missing
    if not title:
        for field in soup.select('.article__content__view__field'):
            label_el = field.select_one('.article__content__view__field__label')
            if label_el and 'Job Title' in label_el.get_text():
                value_el = field.select_one('.article__content__view__field__value')
                if value_el:
                    title = value_el.get_text(strip=True)
                    break
    
    # 2. Extract Fields and Description
    fields = []
    seen_fields = set()
    description_parts = []
    
    # Job pages in this format are structured as a series of <article> elements
    articles = soup.select('article.article--details')
    
    for article in articles:
        header_el = article.select_one('.article__header__text__title')
        header_text = header_el.get_text(strip=True) if header_el else ""
        
        # Heuristic to identify the metadata/fields section vs. description sections
        # Based on example_job.html, "Job Details" contains the short metadata fields.
        is_metadata_article = "Job Details" in header_text or "regular-fields--cols-2Z" in article.get('class', [])
        
        if is_metadata_article:
            # Extract labeled fields from this specific section
            for field_div in article.select('.article__content__view__field'):
                label_node = field_div.select_one('.article__content__view__field__label')
                value_node = field_div.select_one('.article__content__view__field__value')
                
                if label_node and value_node:
                    label = label_node.get_text(strip=True)
                    value = value_node.get_text(strip=True)
                    
                    if label and value:
                        # Preserve order and deduplicate
                        pair = (label, value)
                        if pair not in seen_fields:
                            fields.append({"label": label, "value": value})
                            seen_fields.add(pair)
        else:
            # This article contributes to the general description (Overview, Benefits, About Us, etc.)
            # Resolve relative URLs to absolute in the HTML fragment
            for tag in article.find_all(['a', 'img']):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
            
            description_parts.append(str(article))

    # If the standard article structure wasn't found, try a broader fallback for description
    if not description_parts and not fields:
        main_content = soup.select_one('main#main') or soup.select_one('.body__content')
        if main_content:
            for tag in main_content.find_all(['a', 'img']):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
            description_parts.append(str(main_content))

    # 3. Finalize Return Structure
    description_html = "\n".join(description_parts) if description_parts else None
    
    description_text = None
    if description_html:
        # Create a temporary soup for clean text extraction
        temp_soup = BeautifulSoup(description_html, 'html.parser')
        # Use a space separator to prevent word merging and normalize whitespace
        raw_text = temp_soup.get_text(separator=' ')
        description_text = " ".join(raw_text.split())

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }