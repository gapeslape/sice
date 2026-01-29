def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Locate the container for job listings based on the structure in example_index.html
    job_list = soup.find('ul', class_='list--jobs')
    
    if job_list:
        # Standard Avature structure typically places the job title link within an h3 
        # tag with the class 'article__header__text__title' inside the list items.
        for heading in job_list.find_all('h3', class_='article__header__text__title'):
            link = heading.find('a')
            if link and link.get('href'):
                href = link.get('href').strip()
                if href:
                    full_url = urljoin(base_url, href)
                    if full_url not in seen_urls:
                        seen_urls.add(full_url)
                        job_urls.append(full_url)

    return job_urls