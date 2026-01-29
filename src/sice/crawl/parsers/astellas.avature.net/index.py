def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature index pages organize job postings within article tags with the 'article--result' class
    for article in soup.find_all('article', class_='article--result'):
        # The job detail link is typically the first link in the header or title of the result
        link = article.find('a', href=True)
        if link:
            href = link['href'].strip()
            # Job posting links in Avature typically contain '/JobDetail/'
            if href and '/JobDetail/' in href:
                absolute_url = urljoin(base_url, href)
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls
