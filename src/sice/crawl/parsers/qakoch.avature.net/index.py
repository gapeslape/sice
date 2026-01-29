def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, "html.parser")
    job_urls = []
    seen = set()

    # Avature-style index pages typically list individual job postings within 
    # a list container with the class 'listSingleColumn'.
    # We prioritize links found within this specific structure.
    items = soup.select("ul.listSingleColumn li.listSingleColumnItem a[href]")
    
    # Fallback to searching all links if the specific container-based selection
    # yields no results, ensuring robustness across variations.
    if not items:
        items = soup.find_all("a", href=True)

    for a in items:
        href = a["href"].strip()
        
        # Skip empty links, anchors, or non-navigational protocols
        if not href or href.startswith(("#", "javascript:", "mailto:")):
            continue

        # Resolve relative links to absolute URLs using the provided base_url
        abs_url = urljoin(base_url, href)
        
        # Avature job detail pages consistently include '/JobDetail/' in their path.
        # This is a reliable marker for differentiating job postings from other portal links.
        parsed = urlparse(abs_url)
        if "/JobDetail/" in parsed.path:
            if abs_url not in seen:
                job_urls.append(abs_url)
                seen.add(abs_url)

    return job_urls