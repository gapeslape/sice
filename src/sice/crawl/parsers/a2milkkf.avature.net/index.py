def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Find all h3 headers with the specific class identifying job titles
    for header in soup.find_all('h3', class_='article__header__text__title'):
        link = header.find('a')
        if link and link.get('href'):
            href = link.get('href').strip()
            
            # Skip empty or anchor-only links
            if not href or href.startswith('#') or href.lower().startswith('javascript:'):
                continue

            full_url = urljoin(base_url, href)

            if full_url not in seen_urls:
                seen_urls.add(full_url)
                job_urls.append(full_url)

    return job_urls