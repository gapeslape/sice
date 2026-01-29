def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    if not html:
        return {
            "title": None,
            "description_text": None,
            "description_html": None,
            "fields": []
        }

    soup = BeautifulSoup(html, "html.parser")

    # Extract Title
    title = None
    title_node = soup.select_one(".banner__title")
    if title_node:
        title = title_node.get_text(strip=True)

    # Extract Description
    description_text = None
    description_html = None
    desc_node = soup.select_one(".article__content--description")

    if desc_node:
        # Resolve relative URLs
        for tag in desc_node.find_all(True):
            if tag.has_attr("href"):
                tag["href"] = urljoin(base_url, tag["href"])
            if tag.has_attr("src"):
                tag["src"] = urljoin(base_url, tag["src"])

        description_html = str(desc_node)
        
        # Extract text and normalize whitespace
        # We use newline as separator to preserve some structure, then collapse excessive whitespace
        text = desc_node.get_text(separator="\n", strip=True)
        # Collapse multiple newlines into max 2
        description_text = re.sub(r'\n{3,}', '\n\n', text)

    # Extract Fields
    fields = []
    seen_fields = set()
    
    # We look for label elements, then find their corresponding value sibling
    label_nodes = soup.select(".article--details__label")
    for label_node in label_nodes:
        label = label_node.get_text(strip=True)
        
        # Value is expected to be the next sibling with the specific class
        value_node = label_node.find_next_sibling(class_="article--details__value")
        
        if value_node:
            value = value_node.get_text(strip=True)
            
            if label and value:
                field_pair = (label, value)
                if field_pair not in seen_fields:
                    fields.append({"label": label, "value": value})
                    seen_fields.add(field_pair)

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }