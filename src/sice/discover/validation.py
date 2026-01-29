import requests
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from sice.discover.utils import setup_logging

logger = logging.getLogger(__name__)

def check_subdomain_reachability(subdomain, timeout=5):
    """
    Checks if a subdomain has an HTTP/HTTPS server serving content.
    Returns (is_reachable, status_code, final_url)
    """
    # Try HTTPS first
    protocols = ["https://", "http://"]
    
    for protocol in protocols:
        url = f"{protocol}{subdomain}"
        try:
            # Use allow_redirects=True to follow to the final destination
            response = requests.get(url, timeout=timeout, allow_redirects=True)
            # If we get a successful status code, it's serving content
            if 200 <= response.status_code < 400:
                return True, response.status_code, response.url
        except requests.exceptions.RequestException:
            # Try the next protocol if this one fails
            continue
            
    return False, None, None

def validate_subdomains(subdomains, max_workers=20):
    """
    Validates a list of subdomains in parallel.
    """
    logger.info(f"Validating {len(subdomains)} subdomains with {max_workers} workers...")
    valid_subdomains = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_sub = {executor.submit(check_subdomain_reachability, sub): sub for sub in subdomains}
        
        completed = 0
        for future in as_completed(future_to_sub):
            sub = future_to_sub[future]
            try:
                is_valid, status, final_url = future.result()
                if is_valid:
                    valid_subdomains.append({
                        'subdomain': sub,
                        'status': status,
                        'final_url': final_url
                    })
            except Exception as e:
                logger.debug(f"Error validating {sub}: {e}")
            
            completed += 1
            if completed % 100 == 0:
                logger.info(f"Progress: {completed}/{len(subdomains)} validated. Found {len(valid_subdomains)} valid so far.")

    logger.info(f"Validation complete. Found {len(valid_subdomains)} reachable subdomains.")
    return valid_subdomains

if __name__ == "__main__":
    setup_logging()
    # Test with a few known ones
    test_subs = ["google.com", "github.com", "invalid.example.com", "ally.avature.net"]
    results = validate_subdomains(test_subs)
    for res in results:
        print(res)
