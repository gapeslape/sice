def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature index pages typically structure job results within article tags with specific classes.
    # Based on the provided example, job links are contained within h3 titles inside these articles.
    articles = soup.find_all('article', class_='article--result')
    for article in articles:
        # Targeting the job title link which points to the JobDetail page
        title_h3 = article.find('h3', class_='article__header__text__title')
        if title_h3:
            link_tag = title_h3.find('a', href=True)
            if link_tag:
                href = link_tag['href'].strip()
                if href and not href.startswith('#'):
                    abs_url = urljoin(base_url, href)
                    if abs_url not in seen:
                        job_urls.append(abs_url)
                        seen.add(abs_url)

    return job_urls