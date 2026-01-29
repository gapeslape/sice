from bs4 import BeautifulSoup
from urllib.parse import urljoin

def parse_job_page(html, base_url):
    soup = BeautifulSoup(html, 'html.parser')

    # Title
    title_tag = soup.select_one('.banner__text__title')
    title = title_tag.get_text(strip=True) if title_tag else None
    if not title:
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            title = meta_title.get('content')

    # Fields and Description
    fields = []
    description_parts = []
    seen_fields = set()

    all_fields = soup.select('.article__content__view__field')

    for field_div in all_fields:
        label_div = field_div.select_one('.article__content__view__field__label')
        value_div = field_div.select_one('.article__content__view__field__value')
        
        if not value_div:
            continue
            
        value_text = value_div.get_text(" ", strip=True)
        # Skip if value is effectively empty
        if not value_text:
            continue

        label_text = label_div.get_text(strip=True) if label_div else ""
        
        # Determine if Description or Field
        classes = field_div.get('class', [])
        
        is_rich = '--rich-text' in classes
        is_title = 'title' in classes
        
        # Heuristic: Block tags inside value indicate description content
        has_block_tags = value_div.find(['p', 'ul', 'div', 'ol', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'table']) is not None
        
        if is_rich or is_title or has_block_tags:
            # Resolve relative links
            for tag in value_div.find_all(['a', 'img']):
                if tag.name == 'a' and tag.get('href'):
                    tag['href'] = urljoin(base_url, tag['href'])
                elif tag.name == 'img' and tag.get('src'):
                    tag['src'] = urljoin(base_url, tag['src'])
            
            description_parts.append(value_div.decode_contents())
            
        else:
            # Metadata Field
            field_tuple = (label_text, value_text)
            if field_tuple in seen_fields:
                continue
            seen_fields.add(field_tuple)
            
            fields.append({'label': label_text, 'value': value_text})

    # Construct Description
    if description_parts:
        description_html = "".join(description_parts)
        desc_soup = BeautifulSoup(description_html, 'html.parser')
        description_text = desc_soup.get_text(" ", strip=True)
    else:
        description_html = None
        description_text = None

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }