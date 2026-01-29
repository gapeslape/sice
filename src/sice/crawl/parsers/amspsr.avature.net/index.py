def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    for heading in soup.find_all('h3', class_='article__header__text__title'):
        link = heading.find('a')
        if link and link.get('href'):
            full_url = urljoin(base_url, link.get('href'))
            if full_url not in seen_urls:
                job_urls.append(full_url)
                seen_urls.add(full_url)

    return job_urls