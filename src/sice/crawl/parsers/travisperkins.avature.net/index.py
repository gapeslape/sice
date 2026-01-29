def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style job indices typically contain job detail links in <a> tags
    # that include '/JobDetail/' or similar patterns in their href.
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue

        absolute_url = urljoin(base_url, href)
        parsed = urlparse(absolute_url)

        # Identification logic for Avature job detail pages:
        # 1. Path contains '/JobDetail/'
        # 2. Query string contains 'jobId='
        is_job_link = '/JobDetail/' in parsed.path or 'jobId=' in parsed.query

        if is_job_link:
            if absolute_url not in seen:
                job_urls.append(absolute_url)
                seen.add(absolute_url)

    return job_urls