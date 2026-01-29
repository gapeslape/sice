import logging
import sys
import os
from urllib.parse import urlparse

def setup_logging(level=logging.INFO):
    """Configures basic logging for the system."""
    logging.basicConfig(
        level=level,
        format='%(message)s',
        handlers=[
            logging.StreamHandler(sys.stderr)
        ]
    )

def extract_domain(url: str) -> str:
    """Extracts a domain from a URL or a plain domain string."""
    url = url.strip()
    if not url:
        return ""

    # If line is "example.com" (no scheme), urlparse treats it as a path
    if "://" not in url:
        url = "https://" + url

    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Strip credentials if present (user:pass@host)
        if "@" in domain:
            domain = domain.split("@", 1)[1]

        # Strip port if present (host:443)
        if ":" in domain:
            domain = domain.split(":", 1)[0]
        
        return domain
    except Exception:
        return ""

def load_subdomains(file_path):
    """Loads subdomains from a file, one per line."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return sorted(list(set(line.strip() for line in f if line.strip())))
    except FileNotFoundError:
        return []

def save_subdomains(file_path, subdomains):
    """Saves subdomains to a file or stdout if file_path is None. One per line, unique and sorted."""
    unique_subs = sorted(list(set(subdomains)))
    
    if file_path:
        dir_name = os.path.dirname(file_path)
        if dir_name:
            os.makedirs(dir_name, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            for sub in unique_subs:
                f.write(f"{sub}\n")
    else:
        for sub in unique_subs:
            print(sub)
