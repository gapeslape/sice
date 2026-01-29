def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Method 1: Standard Avature list structure
    # Many Avature sites use h3 with class 'article__header__text__title' for job titles
    for h3 in soup.find_all('h3', class_='article__header__text__title'):
        a_tag = h3.find('a', href=True)
        if a_tag:
            full_url = urljoin(base_url, a_tag['href'].strip())
            if full_url not in seen_urls:
                job_urls.append(full_url)
                seen_urls.add(full_url)

    # Method 2: Fallback to link pattern matching
    # If no jobs found via structure, look for standard Avature 'JobDetail' links
    if not job_urls:
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href'].strip()
            # Avature job links typically contain '/JobDetail/'
            if '/JobDetail/' in href:
                full_url = urljoin(base_url, href)
                # Filter out social share links which might contain the job URL as a query param
                parsed = urlparse(full_url)
                if '/JobDetail/' in parsed.path:
                    if full_url not in seen_urls:
                        job_urls.append(full_url)
                        seen_urls.add(full_url)

    return job_urls