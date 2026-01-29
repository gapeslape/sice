def parse_job_page(html, base_url):
    """
    Parses a single job posting page and extracts its structured content.
    Targeted at Avature-based job portals like the one defined in tmp/example_job.html.
    """
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # The job title is typically found in an <h2> tag within the banner area.
    title_elem = soup.select_one('h2.banner__text__title')
    title = title_elem.get_text(strip=True) if title_elem else None
    
    # Fallback to Open Graph meta tags which usually contain the specific job title
    if not title:
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            title = meta_title.get('content', '').strip()
    
    # Final fallback to cleaning the page title
    if not title and soup.title:
        title = soup.title.get_text(strip=True).split(' - ')[0].strip()

    fields = []
    description_html_parts = []
    description_text_parts = []

    # 2. Extract Fields and Description from the main content area
    # In this template, the main content is within 'div.grid__item--main'.
    main_content = soup.select_one('div.grid__item--main')
    if main_content:
        # Avature sections are typically <article class="article article--details">.
        articles = main_content.select('article.article--details')
        for article in articles:
            header_elem = article.select_one('h3.article__header__text__title')
            article_label = header_elem.get_text(strip=True) if header_elem else None
            
            # An article may contain one or more field/value pairs.
            value_containers = article.select('.article__content__view__field')
            if not value_containers:
                continue

            for container in value_containers:
                # Find the specific value element, fallback to the container itself.
                value_elem = container.select_one('.article__content__view__field__value') or container
                
                # Resolve relative URLs to absolute using base_url.
                for tag in value_elem.find_all(['a', 'img']):
                    if tag.name == 'a' and tag.get('href'):
                        tag['href'] = urljoin(base_url, tag['href'])
                    elif tag.name == 'img' and tag.get('src'):
                        tag['src'] = urljoin(base_url, tag['src'])

                value_text = value_elem.get_text(strip=True)
                if not value_text and not value_elem.find('img'):
                    continue

                # Identify if this part is a metadata field or general description.
                # Heuristic: Fields have a label and are short/simple (not containing lists/paragraphs).
                is_rich = value_elem.find(['p', 'ul', 'li', 'img', 'iframe']) is not None
                
                # Check for specific sub-labels (common in benefits or sidebar sections).
                sub_label_elem = container.select_one('span[class*="header-"][class*="__text"]')
                label = sub_label_elem.get_text(strip=True) if sub_label_elem else article_label

                if label and not is_rich and len(value_text) < 150:
                    fields.append({'label': label, 'value': value_text})
                else:
                    # Everything else is considered part of the general job description.
                    description_html_parts.append(str(value_elem))
                    description_text_parts.append(value_text)

    # 3. Deduplicate fields while preserving on-page order.
    unique_fields = []
    seen = set()
    for f in fields:
        l = f['label'].strip(':').strip()
        v = f['value'].strip()
        if l and v and (l, v) not in seen:
            unique_fields.append({'label': l, 'value': v})
            seen.add((l, v))

    # 4. Construct final return dictionary.
    description_html = "\n".join(description_html_parts) if description_html_parts else None
    # Normalize whitespace for the plain text version.
    description_text = " ".join(" ".join(description_text_parts).split()) if description_text_parts else None

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': unique_fields
    }