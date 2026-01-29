def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    if not html:
        return {
            "title": None,
            "description_text": None,
            "description_html": None,
            "fields": []
        }

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Job Title
    # Targeted using itemprop as it's the most specific according to Schema.org standards
    title_elem = soup.find(attrs={"itemprop": "title"}) or soup.find(class_="pageTitle1")
    title = title_elem.get_text(strip=True) if title_elem else None

    # 2. Extract Description (HTML and Text)
    desc_elem = soup.find(attrs={"itemprop": "description"}) or soup.find(class_="jobDetailDescription")
    
    description_text = None
    description_html = None
    
    if desc_elem:
        # Create a deep copy to resolve relative URLs without affecting the original soup
        desc_clone = copy.deepcopy(desc_elem)
        for tag in desc_clone.find_all(True):
            for attr in ['href', 'src']:
                if tag.has_attr(attr):
                    tag[attr] = urljoin(base_url, tag[attr])
        
        description_html = str(desc_clone)
        # Normalize whitespace in the plain text version
        description_text = " ".join(desc_elem.get_text().split())

    # 3. Extract Metadata Fields
    fields = []
    seen_fields = set() # To handle deduplication

    container = soup.find(class_="jobDetail")
    if container:
        # Search through paragraphs, divs, and list items for labeled data
        for cand in container.find_all(['p', 'div', 'li']):
            # Skip elements that belong to the description or title to avoid overlap
            if desc_elem and (cand == desc_elem or desc_elem in cand.parents):
                continue
            if title_elem and (cand == title_elem or title_elem in cand.parents):
                continue
            # Skip navigation or social elements
            if any(cls in cand.get('class', []) for cls in ['mainNavigationStatusAdditional', 'jdLogoCont', 'jobShare']):
                continue

            label, value = None, None

            # Pattern A: Labeled via a child element ending in a colon (e.g., <span class="tGrey">Ref#:</span>)
            label_node = cand.find(lambda t: t.name in ['span', 'strong', 'b', 'label'] 
                                   and t.get_text(strip=True).endswith(':') 
                                   and len(t.get_text(strip=True)) < 50)
            if label_node:
                l_text = label_node.get_text(strip=True)
                label = l_text.rstrip(':').strip()
                # The value is the text in the container after the label node
                value = cand.get_text(strip=True).replace(l_text, '', 1).strip()
            
            # Pattern B: Direct text containing a colon (e.g., "Ref#: 147136")
            if not label:
                text = cand.get_text(strip=True)
                if ':' in text and 0 < text.find(':') < 40 and '\n' not in text.split(':', 1)[0]:
                    parts = text.split(':', 1)
                    label, value = parts[0].strip(), parts[1].strip()

            # Pattern C: Microdata attributes (e.g., itemprop="jobLocation")
            if not label and cand.has_attr('itemprop'):
                prop = cand['itemprop']
                if prop not in ['title', 'description']:
                    label = prop.replace('job', '').capitalize()
                    value = cand.get_text(strip=True)

            # Pattern D: Specific class-based fallbacks (e.g., Company name p tags in Avature)
            if not label and 'tPad05' in cand.get('class', []) and not cand.find():
                val = cand.get_text(strip=True)
                if val and val != title:
                    label, value = "Company", val

            # Validate, deduplicate, and store
            if label and value:
                label, value = label.strip(), value.strip()
                if label and value:
                    # Deduplicate using lowercase comparison to catch slight variations
                    key = (label.lower(), value.lower())
                    if key not in seen_fields:
                        fields.append({"label": label, "value": value})
                        seen_fields.add(key)

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }