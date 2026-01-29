Write a Python function that parses a single job posting page and extracts its structured content.

## Input files / context
- The HTML structure to target is defined by @tmp/example_job.html (use it as the ground truth for selectors and patterns).

## Requirements
- Output only the function (no extra text, no examples).
- Function signature must be: parse_job_page(html, base_url)
  - html: the raw HTML string of the job post page
  - base_url: the URL where this HTML was fetched (may be needed to resolve relative links within the description)
- The function must include any imports it needs inside the function.
- Assume beautifulsoup4 is installed on the system.

## Return value

Return a dict with exactly these keys:
- title: str | None
- description_text: str | None (plain text version of the job description; normalize whitespace)
- description_html: str | None (HTML string of the job description section as it appears on the page; resolve relative URLs to absolute using base_url where applicable)
- fields: list[dict] where each element has:
  - label: str
  - value: str

## Behavior
- Parse the HTML using BeautifulSoup.
- Extract job title, the job description (both text and HTML), and any labeled metadata fields (based on @tmp/example_job.html).
- IMPORTANT: extract the job title not the general title of the page.
- fields are short descriptions of the job (location, job title, salary, etc.). fields should never be obtained from the general description.
- fields must preserve the on-page order, be deduplicated if the page repeats the same label/value pairs, and skip empty labels/values. 
- Be defensive: if an element is missing, return None for that top-level value (or an empty list for fields) rather than raising.