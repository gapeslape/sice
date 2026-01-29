def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Avature index pages typically structure job results within 'article' tags
    # with the title link inside an 'h3' having class 'article__header__text__title'.
    # We iterate through all links to ensure discovery order is preserved.
    for a_tag in soup.find_all('a', href=True):
        href = a_tag['href'].strip()
        
        # Skip empty, anchor-only, or non-http links
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue
            
        # Standard Avature job postings contain 'JobDetail' in the URL.
        # We also look for links within the specific heading structure identified in the example.
        if 'JobDetail' in href or a_tag.find_parent('h3', class_='article__header__text__title'):
            full_url = urljoin(base_url, href)
            
            if full_url in seen_urls:
                continue
                
            parsed = urlparse(full_url)
            
            # Filter out social media sharing links which often include the job URL as a query parameter.
            if any(social in parsed.netloc for social in ['facebook.com', 'twitter.com', 'linkedin.com', 'sharer']):
                continue
            
            # Verify it is a JobDetail page by checking the path or the jobId query parameter.
            if '/JobDetail' in parsed.path or 'jobId=' in parsed.query:
                job_urls.append(full_url)
                seen_urls.add(full_url)

    return job_urls