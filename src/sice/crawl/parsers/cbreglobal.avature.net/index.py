def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Target the job card container and then the specific link class
    # based on the structure in example_index.html
    for article in soup.select('article.article--result'):
        link = article.select_one('a.link')
        if link and link.get('href'):
            href = link.get('href').strip()
            if href:
                full_url = urljoin(base_url, href)
                if full_url not in seen_urls:
                    seen_urls.add(full_url)
                    job_urls.append(full_url)

    return job_urls