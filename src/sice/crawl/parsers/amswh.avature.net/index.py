def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Based on the structure in example_index.html, job postings are identified
    # by anchor tags with classes 'link--searchJobs' (title) and 'link--job' (read more).
    target_classes = ['link--searchJobs', 'link--job']
    
    for link in soup.find_all('a', class_=target_classes):
        href = link.get('href')
        if href:
            full_url = urljoin(base_url, href)
            if full_url not in seen_urls:
                seen_urls.add(full_url)
                job_urls.append(full_url)

    return job_urls