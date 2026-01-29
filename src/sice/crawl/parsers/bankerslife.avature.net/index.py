def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'utf-8')
    job_urls = []
    seen_urls = set()

    # Avature-style index pages typically list individual job postings with links 
    # containing '/JobDetail/' in their URL path.
    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href'].strip()
        if not href or href.startswith('#') or href.startswith('javascript:'):
            continue
            
        # Resolve relative links to absolute URLs using the provided base_url
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        
        # Filter for job postings based on the standard Avature URL pattern observed
        # in the structure of the site. Checking that '/JobDetail/' is in the path 
        # component of the URL helps exclude social sharing links (like LinkedIn or 
        # Facebook) that might include the job URL only as a query parameter.
        if '/JobDetail/' in parsed.path:
            if full_url not in seen_urls:
                seen_urls.add(full_url)
                job_urls.append(full_url)
                
    return job_urls