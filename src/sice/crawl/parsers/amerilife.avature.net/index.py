def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    for h3 in soup.find_all('h3', class_='article__header__text__title'):
        a_tag = h3.find('a')
        if a_tag and a_tag.get('href'):
            full_url = urljoin(base_url, a_tag['href'])
            if full_url not in seen_urls:
                job_urls.append(full_url)
                seen_urls.add(full_url)

    return job_urls