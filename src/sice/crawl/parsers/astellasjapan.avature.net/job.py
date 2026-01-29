def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import copy

    soup = BeautifulSoup(html, 'html.parser')

    # 1. Extract Fields
    # Metadata fields are labeled pairs (e.g., Location: Toyama).
    # Based on example_job.html, they appear in <p class="paragraph"> with <strong> label.
    fields = []
    seen_fields = set()
    for p in soup.find_all('p', class_='paragraph'):
        strong = p.find('strong')
        if strong:
            label_raw = strong.get_text()
            label = label_raw.strip().rstrip(':').strip()

            full_text = p.get_text()
            # Extract the value by removing the label text from the paragraph text
            value = full_text.replace(label_raw, '', 1).strip().lstrip(':').strip()
            # Normalize internal whitespace
            value = " ".join(value.split())

            if label and value:
                if (label, value) not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add((label, value))

    # 2. Extract Job Title
    # Priority 1: The main banner heading (h2 with class banner__text__title)
    title = None
    title_tag = soup.find('h2', class_='banner__text__title')
    if title_tag:
        title = title_tag.get_text(strip=True)

    # Priority 2: Use "Job Advert Title" from the fields if banner is missing
    if not title:
        for f in fields:
            if f['label'].lower() in ['job advert title', 'job title', 'position']:
                title = f['value']
                break

    # Priority 3: Meta tags (og:title)
    if not title:
        og_title = soup.find('meta', property='og:title')
        if og_title:
            title = og_title.get('content', '').strip()

    # 3. Extract Description
    description_text = None
    description_html = None
    # Target the rich text area specifically designated as description
    desc_tag = soup.find(attrs={"itemprop": "description"}) or soup.find('div', class_='article__content--rich-text')

    if desc_tag:
        # Normalize whitespace for plain text version
        description_text = " ".join(desc_tag.get_text().split())

        # Create a deep copy to modify URLs without affecting the original soup
        desc_copy = copy.deepcopy(desc_tag)
        for tag in desc_copy.find_all(True):
            if tag.has_attr('href'):
                tag['href'] = urljoin(base_url, tag['href'])
            if tag.has_attr('src'):
                tag['src'] = urljoin(base_url, tag['src'])

        description_html = str(desc_copy)

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }