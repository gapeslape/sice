def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Based on the structure in example_index.html, job postings are represented
    # by <article> elements with the class 'article--result'.
    # The primary link to the job detail page is located within the <h3> header.
    for article in soup.select('article.article--result'):
        # Find the link tag inside the h3 title
        link_tag = article.select_one('h3 a[href]')
        if link_tag:
            href = link_tag['href'].strip()
            
            # Identify valid job links; typically they contain 'JobDetail' 
            # or a jobId parameter as seen in the ground truth.
            if href and ('JobDetail' in href or 'jobId=' in href):
                absolute_url = urljoin(base_url, href)
                
                # Deduplicate while preserving discovery order
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls