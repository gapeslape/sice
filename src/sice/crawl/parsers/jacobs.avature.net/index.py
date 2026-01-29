def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style index pages typically organize job postings within article elements 
    # with the 'article--result' class or within a specific results container.
    results_containers = soup.select('.section__content__results, article.article--result')
    
    # If no specific containers are found, search the entire document
    if not results_containers:
        results_containers = [soup]

    for container in results_containers:
        # Skip containers that explicitly state no jobs were found
        if "No jobs found" in container.get_text():
            continue

        for link in container.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:')):
                continue
            
            # Resolve to absolute URL and remove fragment
            absolute_url = urljoin(base_url, href).split('#')[0]
            parsed = urlparse(absolute_url)
            
            # Identify job detail links by checking for standard Avature path terms or query parameters
            # Path terms: JobDetail, FolderDetail, PipelineDetail
            # Query terms: jobId, pipelineId, folderId
            is_job_path = any(term in parsed.path for term in ['JobDetail', 'FolderDetail', 'PipelineDetail'])
            is_job_query = any(term in parsed.query for term in ['jobId=', 'pipelineId=', 'folderId='])
            
            # Exclude navigational, action, or non-detail pages
            is_excluded = any(term in parsed.path for term in ['SearchJobs', 'Login', 'Join', 'ApplyFlowCheck', 'SearchPipelines'])
            
            if (is_job_path or is_job_query) and not is_excluded:
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    # Fallback: search the entire page if no jobs were found in preferred containers
    if not job_urls:
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:')):
                continue
            
            absolute_url = urljoin(base_url, href).split('#')[0]
            parsed = urlparse(absolute_url)
            
            if any(term in parsed.path for term in ['JobDetail', 'FolderDetail']) and \
               not any(term in parsed.path for term in ['SearchJobs', 'Login', 'Join']):
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls