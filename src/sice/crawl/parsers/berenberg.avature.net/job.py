def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    title = None
    # Target specific title container found in example_job.html
    title_elem = soup.select_one('.article__header__text__title--5 .article__content__view__field__value')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to OpenGraph title
    if not title:
        og_meta = soup.find('meta', property='og:title')
        if og_meta:
            title = og_meta.get('content')
            
    # Fallback to page <title> tag (clean up common patterns like "Title - Company")
    if not title:
        page_title = soup.find('title')
        if page_title:
            title = page_title.get_text(strip=True).split(' - ')[0].strip()

    # 2. Extract Fields (labeled metadata)
    fields = []
    seen_fields = set()
    # Find all field containers on the page
    field_containers = soup.select('.article__content__view__field')
    for container in field_containers:
        label_node = container.select_one('.article__content__view__field__label')
        value_node = container.select_one('.article__content__view__field__value')
        
        if label_node and value_node:
            label = label_node.get_text(strip=True)
            value = value_node.get_text(strip=True)
            
            # Skip empty labels/values and deduplicate while preserving order
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_pair)

    # 3. Extract Job Description (Text and HTML)
    description_text = None
    description_html = None
    desc_node = None
    
    # Heuristic: Find section with header containing "Description"
    for header in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
        header_text = header.get_text().lower()
        if 'description' in header_text or 'beschreibung' in header_text:
            # Navigate to the content container within the same article structure
            article = header.find_parent('article')
            if article:
                potential_desc = article.select_one('.article__content__view__field__value')
                if potential_desc:
                    desc_node = potential_desc
                    break
    
    # Fallback: Find an article with content but no labels (excluding the title area)
    if not desc_node:
        for article in soup.select('article.article--details'):
            val_node = article.select_one('.article__content__view__field__value')
            has_label = article.select_one('.article__content__view__field__label')
            is_title = article.select_one('.article__header__text__title--5') or (val_node == title_elem)
            
            if val_node and not has_label and not is_title:
                desc_node = val_node
                break

    if desc_node:
        # Resolve relative URLs to absolute in the description HTML
        for tag in desc_node.find_all(['a', 'img']):
            if tag.name == 'a' and tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            elif tag.name == 'img' and tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])
        
        description_html = str(desc_node)
        
        # Normalize whitespace for plain text version
        raw_text = desc_node.get_text(separator=' ', strip=True)
        description_text = re.sub(r'\s+', ' ', raw_text).strip()

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }