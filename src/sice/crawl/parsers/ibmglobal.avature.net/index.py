def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style index pages typically organize job postings within article elements 
    # with the 'article--result' class, as seen in the provided example_index.html.
    results = soup.select('article.article--result')
    
    # We iterate through the identified result containers first.
    # If no containers are found, we search the entire page as a fallback.
    targets = results if results else [soup]

    for target in targets:
        for link in target.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
                continue
            
            absolute_url = urljoin(base_url, href)
            if absolute_url in seen:
                continue
            
            parsed = urlparse(absolute_url)
            
            # Identify job detail links by checking for 'JobDetail', 'FolderDetail', or 'ProjectDetail'
            # in the path, or common ID parameters in the query string.
            is_job = any(term in parsed.path for term in ['JobDetail', 'FolderDetail', 'ProjectDetail']) or \
                     any(term in parsed.query for term in ['jobId=', 'pipelineId=', 'projectId='])
            
            if is_job:
                # Exclude common navigational or functional links that might match the pattern
                if any(nav in parsed.path for nav in ['SearchJobs', 'Login', 'Register', 'Join']):
                    continue
                
                job_urls.append(absolute_url)
                seen.add(absolute_url)

    # Secondary fallback: if no jobs were found within specific containers but containers existed,
    # search the rest of the page for any valid job links.
    if not job_urls and results:
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:')):
                continue
                
            absolute_url = urljoin(base_url, href)
            if absolute_url in seen:
                continue
                
            parsed = urlparse(absolute_url)
            if any(term in parsed.path for term in ['JobDetail', 'FolderDetail', 'ProjectDetail']) or \
               any(term in parsed.query for term in ['jobId=', 'pipelineId=', 'projectId=']):
                if any(nav in parsed.path for nav in ['SearchJobs', 'Login', 'Register', 'Join']):
                    continue
                job_urls.append(absolute_url)
                seen.add(absolute_url)

    return job_urls