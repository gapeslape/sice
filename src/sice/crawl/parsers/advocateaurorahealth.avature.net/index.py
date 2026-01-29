def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    for a in soup.find_all('a', class_='link', href=True):
        href = a['href'].strip()
        if not href:
            continue

        full_url = urljoin(base_url, href)

        if '/JobDetail/' in full_url and full_url not in seen:
            job_urls.append(full_url)
            seen.add(full_url)

    return job_urls