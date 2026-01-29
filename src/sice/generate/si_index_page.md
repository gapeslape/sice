Write a Python function that extracts job posting URLs from an Avature-style index page.

## Input files / context
- The HTML structure to target is defined by @tmp/example_index.html (use it as the ground truth for selectors and link patterns).

## Requirements
- Output only the function (no extra text, no imports outside the function, no examples).
- Function signature must be: parse_index_page(html, base_url)
  - html: the raw HTML string of the index page
  - base_url: the URL where this HTML was fetched (used to resolve relative links)
- The function must include any imports it needs inside the function.
- Assume beautifulsoup4 is installed on the system (i.e., importing BeautifulSoup is allowed).

## Behavior
- Parse the HTML using BeautifulSoup.
- Find all links that correspond to individual job postings, based on the structure in @tmp/example_index.html.
- Return a deduplicated list of absolute job URLs (resolved with urljoin(base_url, href)), preserving discovery order.
- Ignore empty/invalid href values and non-job links.