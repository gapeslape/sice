def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Strategy: Banner title is usually the most accurate job title on these pages.
    title = None
    title_el = soup.select_one('.banner__text__title')
    if title_el:
        title = title_el.get_text(strip=True)
    
    # Fallback: Look for labeled fields that might contain the title
    if not title:
        for fd in soup.select('.article__content__view__field'):
            l_el = fd.select_one('.article__content__view__field__label')
            v_el = fd.select_one('.article__content__view__field__value')
            if l_el and v_el:
                label_text = l_el.get_text(strip=True).lower()
                if any(x in label_text for x in ['titre de l\'emploi', 'job title', 'position']):
                    title = v_el.get_text(strip=True)
                    break
    
    # Fallback: Use OpenGraph title or first h2/h1
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content')
        else:
            h_el = soup.select_one('main h2, main h1')
            if h_el:
                title = h_el.get_text(strip=True)

    # 2. Extract Fields and Description
    # We categorize articles into "metadata" (fields) or "description" based on their structure and content.
    fields = []
    seen_fields = set()
    description_html_parts = []
    description_text_parts = []
    
    articles = soup.select('article.article--details')
    
    for article in articles:
        header_el = article.select_one('.article__header__text__title, h3')
        header_text = header_el.get_text(strip=True).lower() if header_el else ""
        
        field_divs = article.select('.article__content__view__field')
        labeled_in_article = []
        for fd in field_divs:
            l_el = fd.select_one('.article__content__view__field__label')
            v_el = fd.select_one('.article__content__view__field__value')
            if l_el and v_el:
                l_txt = l_el.get_text(strip=True).rstrip(':').strip()
                v_txt = v_el.get_text(strip=True)
                if l_txt and v_txt:
                    labeled_in_article.append((l_txt, v_txt))
        
        # Heuristic to distinguish description sections from metadata sections
        is_description = False
        # If header suggests it's description content
        if any(x in header_text for x in ['description', 'exigence', 'requirement', 'about', 'sujet', 'profil']):
            is_description = True
        # If article has no labels but has values (common for main description blocks)
        elif not labeled_in_article and article.select_one('.article__content__view__field__value'):
            is_description = True
        # If it has a single label but very long text (e.g., Organization Description)
        elif len(labeled_in_article) == 1 and len(labeled_in_article[0][1]) > 250:
            is_description = True
        
        if is_description:
            # Construct description from header and content
            part_html = ""
            if header_el:
                description_text_parts.append(header_el.get_text(strip=True))
                part_html += str(header_el)
            
            content_div = article.select_one('.article__content')
            if content_div:
                # Resolve relative URLs to absolute in the HTML part
                for tag in content_div.find_all(['a', 'img']):
                    if tag.name == 'a' and tag.has_attr('href'):
                        tag['href'] = urljoin(base_url, tag['href'])
                    if tag.name == 'img' and tag.has_attr('src'):
                        tag['src'] = urljoin(base_url, tag['src'])
                
                part_html += str(content_div)
                description_text_parts.append(content_div.get_text(separator=' ', strip=True))
            
            if part_html:
                description_html_parts.append(part_html)
        else:
            # Extract labeled metadata fields
            for l, v in labeled_in_article:
                if (l, v) not in seen_fields:
                    fields.append({'label': l, 'value': v})
                    seen_fields.add((l, v))

    # 3. Finalize Output
    description_html = "".join(description_html_parts) if description_html_parts else None
    
    raw_text = " ".join(description_text_parts)
    description_text = re.sub(r'\s+', ' ', raw_text).strip() if description_text_parts else None

    # Final check for title if none was found (e.g. if banner title was missing but field was found)
    if not title and fields:
        for f in fields:
            if any(x in f['label'].lower() for x in ['titre', 'title', 'position']):
                title = f['value']
                break

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }