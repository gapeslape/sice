def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, "html.parser")
    job_urls = []
    seen = set()

    # Avature-style index pages wrap job postings in <article> elements with "article--result" class.
    for article in soup.find_all("article", class_="article--result"):
        # Extract all links within the article to find the one pointing to the job detail.
        for a_tag in article.find_all("a", href=True):
            href = a_tag["href"].strip()
            if not href or href == "#":
                continue

            # Resolve the relative URL to an absolute one.
            absolute_url = urljoin(base_url, href)

            # We verify that '/JobDetail/' is in the path to avoid picking up 
            # social share links or apply links that might contain the job ID as a parameter.
            if "/JobDetail/" in urlparse(absolute_url).path:
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls