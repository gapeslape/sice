def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # Extract Job Title
    # Primary selector based on the provided example ground truth
    title = None
    title_elem = soup.select_one('.banner__text__title')
    if title_elem:
        title = title_elem.get_text(strip=True)
    
    # Fallback to most likely title containers if standard banner is missing
    if not title:
        # Check metadata for a clean title
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            # Heuristic to strip page-wide titles if they contain separators
            title = og_title['content'].split(' - ')[0].split(' | ')[0].strip()
        else:
            # Look for a prominent heading that isn't a general section header
            for h in soup.find_all(['h1', 'h2']):
                h_text = h.get_text(strip=True)
                if h_text and len(h_text) < 100:  # Title-like length
                    title = h_text
                    break

    # Extract Fields (labeled metadata)
    # Preservation of order, deduplication, and skipping empty pairs
    fields = []
    seen_fields = set()
    field_containers = soup.select('.article__content__view__field')
    for container in field_containers:
        label_elem = container.select_one('.article__content__view__field__label')
        value_elem = container.select_one('.article__content__view__field__value')
        
        if label_elem and value_elem:
            label = label_elem.get_text(strip=True)
            value = value_elem.get_text(strip=True)
            
            if label and value:
                if (label, value) not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add((label, value))

    # Extract Description
    description_text = None
    description_html = None
    
    # Locate the description article by searching for specific header keywords
    desc_article = None
    for article in soup.find_all('article'):
        header = article.find(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        header_text = header.get_text().lower() if header else ""
        if any(kw in header_text for kw in ['description', 'requirements', 'about', 'responsibilities']):
            desc_article = article
            break
            
    # Fallback: find the first article containing content fields without labels
    if not desc_article:
        for article in soup.find_all('article'):
            if any(f for f in article.select('.article__content__view__field') if not f.select_one('.article__content__view__field__label')):
                desc_article = article
                break

    if desc_article:
        desc_parts_html = []
        desc_parts_text = []
        
        # Collect values from fields without labels (these typically form the main content)
        for field in desc_article.select('.article__content__view__field'):
            if not field.select_one('.article__content__view__field__label'):
                val_elem = field.select_one('.article__content__view__field__value')
                if val_elem:
                    # Resolve relative URLs for links and images within the description
                    for tag in val_elem.find_all(['a', 'img']):
                        if tag.name == 'a' and tag.has_attr('href'):
                            tag['href'] = urljoin(base_url, tag['href'])
                        elif tag.name == 'img' and tag.has_attr('src'):
                            tag['src'] = urljoin(base_url, tag['src'])
                    
                    desc_parts_html.append(str(val_elem))
                    desc_parts_text.append(val_elem.get_text(separator=' ', strip=True))
        
        if desc_parts_html:
            description_html = "\n".join(desc_parts_html)
            # Normalize whitespace: convert multiple spaces/newlines into single space
            raw_text = " ".join(desc_parts_text)
            description_text = " ".join(raw_text.split())

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }