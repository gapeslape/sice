def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href']
        # Resolve relative URLs to absolute URLs
        full_url = urljoin(base_url, href)
        
        # Parse the URL to inspect the path component
        parsed_url = urlparse(full_url)
        
        # Filter based on the observed structure: Job URLs contain '/JobDetail/' in the path.
        # This effectively filters out share links (like LinkedIn, Facebook) where the job URL 
        # is present but only as a query parameter (e.g., ?shareUrl=...).
        if '/JobDetail/' in parsed_url.path:
            if full_url not in seen_urls:
                job_urls.append(full_url)
                seen_urls.add(full_url)

    return job_urls