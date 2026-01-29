import requests
import json
import logging
import re
import os
from urllib.parse import urlparse
from sice.discover.utils import setup_logging, extract_domain



logger = logging.getLogger(__name__)

def discover_from_crtsh(domain="avature.net"):
    """
    Discovers subdomains of the given domain using crt.sh.
    """
    logger.info(f"Searching crt.sh for subdomains of {domain}...")
    url = f"https://crt.sh/?q=%.{domain}&output=json"
    
    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        data = response.json()
        
        subdomains = set()
        for entry in data:
            name_value = entry.get('name_value', '')
            for name in name_value.split('\n'):
                name = name.strip().lower()
                if name.startswith('*.'):
                    name = name[2:]
                
                if name.endswith(domain) and re.match(r'^[a-z0-9\.-]+$', name):
                    subdomains.add(name)
        
        logger.info(f"Discovered {len(subdomains)} unique subdomains from crt.sh.")
        return subdomains
    
    except Exception as e:
        logger.error(f"Error during crt.sh discovery: {e}")
        return set()



def discover_from_serper(domain="avature.net"):
    """
    Discovers subdomains using Serper.dev (Google Search API alternative).
    Requires SERPER_API_KEY in .env.
    """
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        logger.warning("SERPER_API_KEY not set in .env. Skipping Serper discovery.")
        logger.info("TIP: Get a free API key at https://serper.dev/")
        return set()

    logger.info(f"Searching Serper.dev for portals on {domain}...")
    subdomains = set()

    in_url = [
        "careers",
        "login",
        "Login",
        "SearchJobs",
    ]

    out_url = [
        "Job-Search",
        "jobid",
        "searchjobsfiltered",
        "folderdetail",
        "applicationmethods",
        "applicationform",
        "resetpassword",
        "relatedjobs",
        "jobdetail"
    ]

    in_url_str = " OR ".join([f"inurl:{word}" for word in in_url])
    out_url_str = " ".join([f"-inurl:{word}" for word in out_url])

    query = f"site:{domain} ({in_url_str}) {out_url_str}"
    
    url = "https://google.serper.dev/search"
    headers = {
        'X-API-KEY': api_key,
        'Content-Type': 'application/json'
    }

    page = 0

    try:
        while True:
            page += 1
            logger.debug(f"Serper query: {query}")
            payload = json.dumps({
                "q": query,
                "page": page
            })
            
            logger.debug(f"Fetching Serper results page {page} using query: {query}")
            response = requests.request("POST", url, headers=headers, data=payload, timeout=30)
            response.raise_for_status()
            res = response.json()

            if not res.get('organic'):
                logger.debug(f"No more organic results on page {page}.")
                break
                
            for item in res['organic']:
                link = item.get('link', '').lower()
                logger.debug(f"Found link: {link}")
                parsed = urlparse(link)
                netloc = parsed.netloc
                if ':' in netloc:
                    netloc = netloc.split(':')[0]
                
                if netloc.endswith(domain):
                    subdomains.add(netloc)
            
            logger.debug(f"Found {len(res['organic'])} results on page {page}. Total subdomains so far: {len(subdomains)}")

            if page >= 100: # Safety limit
                logger.warning("Reached Serper safety limit of 100 pages.")
                break
                
    except Exception as e:
        logger.error(f"Error during Serper discovery: {e}")
        if "403" in str(e):
            logger.error("Check your SERPER_API_KEY. It might be invalid or expired.")

    logger.info(f"Discovered {len(subdomains)} unique subdomains from Serper.dev.")
    return subdomains

def discover_from_file(file_path):
    """
    Discovers domains from a file containing URLs or domains (one per line).
    """
    logger.info(f"Discovering domains from input file: {file_path}...")
    subdomains = set()
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                domain = extract_domain(line)
                if domain:
                    subdomains.add(domain)
        logger.info(f"Extracted {len(subdomains)} unique domains from {file_path}")
    except FileNotFoundError:
        logger.error(f"Input file {file_path} not found.")
    except Exception as e:
        logger.error(f"Error reading {file_path}: {e}")
    
    return subdomains

def discover_subdomains(domain="avature.net", sources=None, **kwargs):
    """
    Aggregates discovery from multiple sources.
    :param domain: Domain to search (used for crtsh and serper)
    :param sources: List of sources to use (e.g., ['crtsh', 'serper', 'file']). If None, uses default.
    :param kwargs: Extra arguments like input_file for file source
    """
    all_subs = set()
    
    # Map sources and their discovery functions
    available_sources = {
        'crtsh': lambda d: discover_from_crtsh(d),
        'serper': lambda d: discover_from_serper(d),
        'file': lambda d: discover_from_file(kwargs.get('input_file'))
    }

    if sources is None:
        # Default sources if none specified
        sources_to_run = ['crtsh', 'serper']
        # If input_file is provided, include it in defaults
        if kwargs.get('input_file'):
            sources_to_run.append('file')
    else:
        sources_to_run = sources

    for source in sources_to_run:
        if source in available_sources:
            if source == 'file' and not kwargs.get('input_file'):
                logger.error("'file' source requested but no input_file provided in kwargs.")
                continue
            all_subs.update(available_sources[source](domain))
    
    logger.info(f"Total unique subdomains discovered: {len(all_subs)}")
    return list(all_subs)

if __name__ == "__main__":
    setup_logging(logging.DEBUG)
    subs = discover_subdomains()
    print(f"Total discovered: {len(subs)}")
    for s in sorted(subs)[:10]:
        print(s)
