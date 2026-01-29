import os
from urllib.parse import urlparse

def clean_domain(url_or_domain: str) -> str:
    """
    Cleans a domain name or URL.
    - Strips whitespace.
    - Extracts hostname from URLs.
    - Removes trailing slashes.
    """
    if not url_or_domain:
        return ""
    
    # Strip whitespace
    cleaned = url_or_domain.strip()
    
    # If it's a URL, parse it
    if cleaned.startswith(('http://', 'https://')):
        parsed = urlparse(cleaned)
        cleaned = parsed.netloc
    else:
        # If it's just a path-like string (e.g. "example.com/path"), get the first part
        # though user specifically asked for URL -> domain.
        # urlparse might handle some cases better if we ensure it looks like a URL
        if "/" in cleaned and "." in cleaned.split("/")[0]:
            # This handles cases like example.com/something without http
            cleaned = cleaned.split("/")[0]

    # Final strip of any remaining whitespace or trailing dots/slashes
    return cleaned.strip().rstrip('/')

def read_domains_from_file(file_path: str) -> list:
    """
    Reads domains from a file.
    - Ignores comments (lines starting with # after stripping).
    - Ignores empty lines.
    - Cleans URLs to domain names.
    - Returns a list of unique domains.
    """
    if not os.path.exists(file_path):
        return []
    
    domains = []
    seen = set()
    
    with open(file_path, 'r') as f:
        for line in f:
            # Strip whitespace and remove comments
            line_content = line.strip().split('#')[0].strip()
            
            # Ignore empty lines
            if not line_content:
                continue
            
            domain = clean_domain(line_content)
            if domain and domain not in seen:
                domains.append(domain)
                seen.add(domain)
                
    return domains

def get_domains(target: str) -> list:
    """
    Get domains from a target string which can be a domain name or a file path.
    """
    if os.path.isfile(target):
        domains = read_domains_from_file(target)
    else:
        domains = [clean_domain(target)]
    return domains
