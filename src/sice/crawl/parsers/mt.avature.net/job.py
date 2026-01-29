def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Priority: Specific H2 class from ground truth, itemprop, then common job title selectors
    title = None
    title_elem = soup.find('h2', class_='section__header__text__title')
    if not title_elem:
        title_elem = soup.find(attrs={"itemprop": "title"})
    if not title_elem:
        title_elem = soup.select_one('.job-title, h1.title, .title, h1, h2')
    
    if title_elem:
        title = title_elem.get_text(strip=True)
    elif soup.find('meta', property='og:title'):
        title = soup.find('meta', property='og:title').get('content')

    # 2. Extract Description and Fields
    # The example_job.html uses itemprop="description" for the main content container
    desc_container = soup.find(attrs={"itemprop": "description"}) or soup.select_one('.article__content, .job-description, #job-description, .description')
    
    fields = []
    seen_fields = set()
    desc_parts_html = []
    desc_parts_text = []

    if desc_container:
        # Iterate over direct children to preserve order and separate labeled fields from content
        for child in desc_container.contents:
            if isinstance(child, str):
                stripped = child.strip()
                if stripped:
                    desc_parts_html.append(str(child))
                    desc_parts_text.append(stripped)
                continue
            
            if child.name is None:
                continue

            # Identify if the element is a structured field (based on the ground truth fieldSet pattern)
            classes = child.get('class', [])
            if isinstance(classes, str):
                classes = classes.split()
            
            is_fieldset = (child.name == 'div' and 'fieldSet' in classes)
            
            if is_fieldset:
                label_elem = child.find(class_='fieldSetLabel')
                value_elem = child.find(class_='fieldSetValue')
                
                label = label_elem.get_text(strip=True) if label_elem else ""
                value_text = value_elem.get_text(strip=True) if value_elem else ""
                
                if label and value_text:
                    # Labeled metadata fields
                    if (label, value_text) not in seen_fields:
                        fields.append({'label': label, 'value': value_text})
                        seen_fields.add((label, value_text))
                    continue # Exclude metadata fields from general description
                
                # If it's a fieldSet but has no label, it's considered description content
                content_elem = value_elem if value_elem else child
            else:
                # Regular description paragraphs or containers (e.g., grids, videos)
                content_elem = child
            
            # Resolve relative URLs to absolute in description components
            for tag in content_elem.find_all(['a', 'img', 'iframe'], recursive=True):
                for attr in ['href', 'src']:
                    if tag.has_attr(attr):
                        tag[attr] = urljoin(base_url, tag[attr])
            
            text_content = content_elem.get_text(separator=' ', strip=True)
            if text_content or content_elem.find(['img', 'iframe']):
                desc_parts_html.append(str(content_elem))
                desc_parts_text.append(text_content)

    description_html = "\n".join(desc_parts_html) if desc_parts_html else None
    description_text = " ".join(desc_parts_text) if desc_parts_text else None

    # Normalize whitespace for the plain text version
    if description_text:
        description_text = re.sub(r'\s+', ' ', description_text).strip()

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }