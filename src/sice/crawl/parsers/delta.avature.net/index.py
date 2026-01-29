def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, "html.parser")
    job_urls = []
    seen = set()

    # According to the Avature structure in the example index page, job postings are 
    # contained within <article> tags with the class "article--result".
    # The primary links to individual job postings are <a> tags with the class "link" 
    # located inside the <h3> titles.
    for article in soup.select('article.article--result'):
        # Target the specific link structure found in the ground truth
        link = article.select_one('h3 a.link')
        if not link:
            continue

        href = link.get('href')
        # Basic validation to ensure we have a valid link and it's a job detail page
        if not href or href.startswith('#') or 'JobDetail' not in href:
            continue

        # Resolve the URL to an absolute path using the provided base_url
        absolute_url = urljoin(base_url, href)

        # Deduplicate results while preserving the order they appear on the page
        if absolute_url not in seen:
            job_urls.append(absolute_url)
            seen.add(absolute_url)

    return job_urls