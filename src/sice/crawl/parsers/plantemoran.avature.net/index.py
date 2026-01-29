def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style index pages typically list individual job postings within 
    # a list container with the class 'listSingleColumn'.
    # We prioritize links found within this specific structure.
    items = soup.select('ul.listSingleColumn li.listSingleColumnItem a[href]')
    
    # If the standard list structure is not found or empty, fallback to searching 
    # all links in the document that match the common Avature job detail pattern.
    if not items:
        items = soup.find_all('a', href=True)

    for a in items:
        href = a['href'].strip()
        
        # Skip empty links, anchors, or non-HTTP protocols
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue

        # Resolve relative links to absolute URLs
        abs_url = urljoin(base_url, href)
        
        # Avature job detail pages consistently include '/JobDetail/' in their path.
        if '/JobDetail/' in urlparse(abs_url).path:
            if abs_url not in seen:
                job_urls.append(abs_url)
                seen.add(abs_url)

    return job_urls