def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Title
    # Looking for the most specific job title element based on the example structure
    title_elem = soup.find('h2', class_='banner__title')
    if not title_elem:
        # Fallback to meta tags if the banner title is missing
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
        else:
            title = soup.title.string if soup.title else None
    else:
        title = title_elem.get_text(strip=True)

    # 2. Extract Fields (Labeled Metadata)
    fields = []
    seen_fields = set()
    
    # Based on example_job.html, fields are in paragraphs with strong tags
    # typically within the first 'article--details' section (Allgemeine Informationen)
    info_section = soup.find('article', class_='article--details')
    if info_section:
        for p in info_section.find_all(['p', 'div'], class_=['paragraph', 'article__content__view']):
            # If it's the container, look at children
            paragraphs = [p] if 'paragraph' in p.get('class', []) else p.find_all('p', class_='paragraph')
            for item in paragraphs:
                strong = item.find('strong')
                if strong:
                    label = strong.get_text(strip=True).lstrip('•').rstrip(':').strip()
                    # Extract the value by splitting on colon or getting text after strong
                    full_text = item.get_text(separator=' ', strip=True)
                    if ':' in full_text:
                        value = full_text.split(':', 1)[1].strip()
                        if label and value and (label, value) not in seen_fields:
                            fields.append({'label': label, 'value': value})
                            seen_fields.add((label, value))

    # 3. Extract Description (Text and HTML)
    desc_elements = soup.find_all(attrs={"itemprop": "description"})
    
    description_text = None
    description_html = None
    
    if desc_elements:
        # Resolve relative URLs in HTML
        for el in desc_elements:
            for tag in el.find_all(['a', 'img']):
                if tag.name == 'a' and tag.has_attr('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                if tag.name == 'img' and tag.has_attr('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
        
        # Combine parts for HTML
        description_html = "".join([str(el) for el in desc_elements]).strip()
        
        # Combine and normalize text
        raw_text = " ".join([el.get_text(separator=' ', strip=True) for el in desc_elements])
        description_text = " ".join(raw_text.split())
        
        if not description_text:
            description_text = None
        if not description_html:
            description_html = None

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }