def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue

        abs_url = urljoin(base_url, href)
        # Identify job postings by looking for '/JobDetail/' in the URL path,
        # which is the standard pattern in Avature-style job indices.
        if '/JobDetail/' in urlparse(abs_url).path:
            if abs_url not in seen:
                job_urls.append(abs_url)
                seen.add(abs_url)

    return job_urls