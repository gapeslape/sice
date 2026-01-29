def parse_index_page(html, base_url):
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin, urlparse

    soup = BeautifulSoup(html, "html.parser")
    job_urls = []
    seen = set()

    # Avature-style index pages typically wrap individual job postings in
    # <article> elements with the "article--result" class.
    for article in soup.select("article.article--result"):
        # Individual job links are usually found in the title (h3) or as "read more" links.
        # We extract all valid links and filter for standard Avature job patterns.
        for a in article.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("#", "javascript:")):
                continue

            absolute_url = urljoin(base_url, href)
            parsed = urlparse(absolute_url)

            # Identify job detail links by checking for common Avature path segments or query parameters.
            # We also verify it's not a common non-job link that might appear in the article.
            is_job_link = (
                "JobDetail" in parsed.path or
                "FolderDetail" in parsed.path or
                "jobId=" in parsed.query or
                "pipelineId=" in parsed.query
            ) and not any(x in parsed.path for x in ["SearchJobs", "Login", "Join", "HowWeHire"])

            if is_job_link:
                if absolute_url not in seen:
                    job_urls.append(absolute_url)
                    seen.add(absolute_url)

    return job_urls