import os
import argparse
from sice.utils.cache import fetch_url
from sice.utils.domains import get_domains
from .engine import create_parser_functions

def main():
    parser = argparse.ArgumentParser(description="Run self-improvement for a given domain or a file of domains.")
    parser.add_argument("target", help="The domain website or a file containing domains (one per line)")
    parser.add_argument("--only-job", action="store_true", help="Only generate job parser, skip index parser")
    
    args = parser.parse_args()
    target = args.target
    only_job = args.only_job

    domains = get_domains(target)

    for domain in domains:
        # Construct the index URL (same logic as in main.py)
        index_url = f"https://{domain}/careers/SearchJobs/"
        
        print(f"\nProcessing domain: {domain}")
        print(f"Fetching index page: {index_url}")
        try:
            html, status_code = fetch_url(index_url)
            if html:
                create_parser_functions(html, domain, only_job=only_job)
            else:
                print(f"Error {status_code}: Could not fetch content for {index_url}")
        except Exception as e:
            print(f"Error {e}: Could not fetch content for {index_url}")

if __name__ == "__main__":
    main()
