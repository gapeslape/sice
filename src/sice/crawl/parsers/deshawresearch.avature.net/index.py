def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        
        # Avature job posting and registration links are typically identified by 
        # pipelineId or jobId parameters in the query string.
        if 'pipelineId=' in href or 'jobId=' in href:
            # Resolve the link to an absolute URL using the provided base_url
            absolute_url = urljoin(base_url, href)
            
            # Deduplicate the URLs while preserving the order of discovery
            if absolute_url not in seen:
                seen.add(absolute_url)
                job_urls.append(absolute_url)

    return job_urls