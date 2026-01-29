def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    soup = BeautifulSoup(html, 'html.parser')
    job_urls = []
    seen_urls = set()

    # Avature-style index pages typically list individual job postings within 
    # H3 headings that have the 'article__header__text__title' class.
    for heading in soup.find_all('h3', class_='article__header__text__title'):
        link = heading.find('a', href=True)
        if link:
            href = link['href'].strip()
            if href:
                # Resolve relative links to absolute URLs using the provided base_url
                full_url = urljoin(base_url, href)
                
                # Deduplicate links while preserving their original discovery order
                if full_url not in seen_urls:
                    seen_urls.add(full_url)
                    job_urls.append(full_url)
    
    return job_urls