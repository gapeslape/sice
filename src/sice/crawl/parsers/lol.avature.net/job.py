def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Extract Job Title
    # Based on example: <h2 class="jobTitle">...</h2>
    title_elem = soup.find(['h1', 'h2', 'h3'], class_=re.compile(r'jobTitle', re.I))
    if not title_elem:
        # Fallback to any h2 or h1 in the main content area if jobTitle class is missing
        main_content = soup.find('div', class_='col2') or soup.find('div', class_='content')
        if main_content:
            title_elem = main_content.find(['h2', 'h1'])
            
    title = title_elem.get_text(strip=True) if title_elem else None

    # 2. Extract Job Description
    # Based on example: <div class="jobDescription">...</div>
    desc_elem = soup.find('div', class_=re.compile(r'jobDescription', re.I))
    
    description_html = None
    description_text = None
    
    if desc_elem:
        # Resolve relative URLs
        for tag in desc_elem.find_all(['a', 'img', 'link'], href=True):
            tag['href'] = urljoin(base_url, tag['href'])
        for tag in desc_elem.find_all(['img', 'script', 'iframe'], src=True):
            tag['src'] = urljoin(base_url, tag['src'])
            
        description_html = str(desc_elem)
        # Normalize whitespace in text version
        description_text = ' '.join(desc_elem.get_text(separator=' ', strip=True).split())

    # 3. Extract Metadata Fields
    # Based on example: jobInfoLocation, jobInfoValue, jobInfoLabel
    fields = []
    seen_fields = set()
    
    # We look in the vicinity of the job title and info sections
    info_container = soup.find('div', class_='col2') or soup.body
    if info_container:
        # Find elements that likely contain metadata
        # Common Avature patterns: jobInfo*, or specific p tags with labels
        field_elems = info_container.find_all(['p', 'div', 'span'], class_=re.compile(r'jobInfo'))
        
        for elem in field_elems:
            text = elem.get_text(strip=True)
            if not text:
                continue
            
            label = None
            value = None
            
            # Pattern 1: "Label: Value"
            if ':' in text:
                parts = text.split(':', 1)
                label = parts[0].strip()
                value = parts[1].strip()
            # Pattern 2: Class-based inference (e.g. jobInfoLocation)
            elif 'jobInfoLocation' in elem.get('class', []):
                label = 'Location'
                value = text
            
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({'label': label, 'value': value})
                    seen_fields.add(field_pair)

    return {
        'title': title,
        'description_text': description_text,
        'description_html': description_html,
        'fields': fields
    }