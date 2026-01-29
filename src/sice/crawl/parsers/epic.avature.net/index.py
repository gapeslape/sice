def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen = set()

    # Avature-style index pages typically list jobs within list items 
    # with classes like "jobResultItem" or "itemJob".
    # The primary link to the job detail is usually in the title header.
    for item in soup.select('li.jobResultItem h3.jobTitleMain a[href], li.itemJob h3.jobTitleMain a[href]'):
        href = item.get('href').strip()
        if not href or href.startswith('#') or href.startswith('javascript:'):
            continue

        absolute_url = urljoin(base_url, href)
        if absolute_url not in seen:
            job_urls.append(absolute_url)
            seen.add(absolute_url)

    # If no links were found via headers, look for "Learn More" or similar links 
    # within the job result items as a fallback.
    if not job_urls:
        for item in soup.select('li.jobResultItem a[href], li.itemJob a[href]'):
            href = item.get('href').strip()
            # Filter for detail-like patterns (e.g., FolderDetail) if present in the example
            if 'FolderDetail' in href and not href.startswith('#'):
                absolute_url = urljoin(base_url, href)
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls