def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style index pages typically organize job postings within article elements 
    # with the 'article--result' class. Individual job links are often found within
    # the title headers (h3) or as 'read more' links.
    results = soup.select('article.article--result')
    
    for result in results:
        # Look for all links within the result article
        for link in result.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:')):
                continue
            
            absolute_url = urljoin(base_url, href)
            parsed = urlparse(absolute_url)
            
            # Identify job detail links by checking for 'JobDetail' or 'FolderDetail' in the path.
            # We check the path specifically to exclude social sharing links that might 
            # include the job URL only as a query parameter.
            if 'JobDetail' in parsed.path or 'FolderDetail' in parsed.path or 'jobId=' in parsed.query or 'pipelineId=' in parsed.query:
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    # Fallback: if no jobs were found within 'article--result' containers, 
    # search the entire page for any links following the same pattern.
    if not job_urls:
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            if not href or href.startswith(('#', 'javascript:')):
                continue
                
            absolute_url = urljoin(base_url, href)
            parsed = urlparse(absolute_url)
            
            if 'JobDetail' in parsed.path or 'FolderDetail' in parsed.path:
                # Exclude common non-job links like SearchJobs or login pages
                if any(x in parsed.path for x in ['SearchJobs', 'Login', 'Join']):
                    continue
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls