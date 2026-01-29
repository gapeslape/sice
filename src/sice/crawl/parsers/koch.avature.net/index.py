def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature index pages organize job postings within article tags with the 'article--result' class.
    # Individual job links are typically found inside these article containers.
    for article in soup.select('article.article--result'):
        for link in article.find_all('a', href=True):
            href = link['href'].strip()
            
            # Ignore empty, anchor, or javascript links
            if not href or href.startswith(('#', 'javascript:')):
                continue
            
            absolute_url = urljoin(base_url, href)
            parsed = urlparse(absolute_url)
            
            # Identify job detail links by checking for 'JobDetail' or 'FolderDetail' in the path,
            # or a 'jobId' parameter in the query string. This mirrors patterns found in 
            # standard Avature portals.
            if '/JobDetail' in parsed.path or '/FolderDetail' in parsed.path or 'jobId=' in parsed.query:
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls