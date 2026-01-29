def parse_job_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin
    import re

    soup = BeautifulSoup(html, "html.parser")

    # Extract the job title from the page content (h1), not the <title> tag.
    title_tag = soup.find("h1", class_=re.compile(r"title--banner|banner__text__title"))
    if not title_tag:
        title_tag = soup.find("h1")
    title = title_tag.get_text(strip=True) if title_tag else None

    # Identify the description section.
    # Based on example_job.html, the main description is in an 'article--details' section
    # that is distinct from the inline metadata section.
    description_html = None
    description_text = None

    desc_article = soup.find("article", class_="article--details", 
                             attrs={"class": lambda c: c and "article--details--inline" not in c})
    
    if desc_article:
        content_view = desc_article.find(class_="article__content__view")
        if content_view:
            # Resolve relative URLs to absolute within the description HTML.
            for tag in content_view.find_all(["a", "img"]):
                attr = "href" if tag.name == "a" else "src"
                val = tag.get(attr)
                if val:
                    tag[attr] = urljoin(base_url, val)
            
            description_html = str(content_view)
            # Normalize whitespace for the plain text version.
            raw_text = content_view.get_text(separator=" ", strip=True)
            description_text = " ".join(raw_text.split())

    # Extract metadata fields.
    # These are short descriptions (location, job type, etc.) found in the inline section.
    # They are excluded from the general description per requirements.
    fields = []
    seen = set()
    
    inline_section = soup.find("article", class_="article--details--inline")
    if inline_section:
        # Find spans that represent specific job metadata.
        for span in inline_section.find_all("span"):
            classes = span.get("class", [])
            label = None
            for cls in classes:
                if cls.startswith("list-item-"):
                    # Use the class suffix to derive a label.
                    label_slug = cls.replace("list-item-", "")
                    # Format label: separate CamelCase and capitalize.
                    label = re.sub(r"([a-z])([A-Z])", r"\1 \2", label_slug).capitalize()
                    break
            
            if label:
                value = span.get_text(strip=True)
                # Ensure field is non-empty and unique.
                if value and (label, value) not in seen:
                    fields.append({"label": label, "value": value})
                    seen.add((label, value))

    return {
        "title": title,
        "description_text": description_text,
        "description_html": description_html,
        "fields": fields
    }