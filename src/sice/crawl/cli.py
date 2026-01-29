import os
import re
import json
import argparse
from datetime import datetime
from sice.crawl.parser_manager import get_parsers_for_domain, discover_parser, PARSERS_DIR
from sice.generate import create_parser_functions
from sice.utils.domains import read_domains_from_file, clean_domain
from sice.utils.cache import fetch_url, get_cache_key
from sice.utils.index import persist_domain_data, update_global_index


def process_domain(domain, self_improve=False, force_job_gen=False):
    """Crawl and scrape a single domain."""
    print(f"Processing domain: {domain}")
    
    # Ensure domain directory exists
    domain_dir = os.path.join("./sites", domain)
    if not os.path.exists(domain_dir):
        os.makedirs(domain_dir)
    
    # Load or initialize index.json
    index_path = os.path.join(domain_dir, "index.json")
    if os.path.exists(index_path):
        with open(index_path, 'r') as f:
            index_data = json.load(f)
    else:
        index_data = {
            "last_crawl": None,
            "offset_param": "jobOffset", # Default
            "jobs": {} # url -> metadata
        }
    
    # Ensure offset_param is present and synced
    if "offset_param" not in index_data:
        index_data["offset_param"] = "jobOffset"
    
    offset_param = index_data["offset_param"]
    offset = 0
    all_job_urls = []
    seen_job_urls = set()
    
    # Load parsers
    index_parser, job_parser = get_parsers_for_domain(domain)
    
    # Ensure domain is clean
    domain = clean_domain(domain)
    base_url = f"https://{domain}"

    # (1) Scrape index pages
    last_html = None
    while True:
        # Construct index URL
        if offset == 0:
            index_url = f"{base_url}/careers/SearchJobs/"
        else:
            index_url = f"{base_url}/careers/SearchJobs/?{offset_param}={offset}"
            
        print(f"  Fetching index page: {index_url} (Offset: {offset})")
        
        try:
            html, status_code = fetch_url(index_url)
            
            if offset == 0:
                index_data["index_status"] = status_code
                index_data["index_url"] = index_url

            if status_code == 406:
                print(f"  CRITICAL: Received 406 status for {index_url}. Terminating crawl.")
                return True # Signal termination

            if status_code >= 400:
                print(f"  Error: Received status {status_code} for {index_url}. Skipping processing.")
                break
            
            # Check for redundant index page
            if offset > 0 and html == last_html:
                print(f"  No more new jobs found (redundant index page detected).")
                break
            last_html = html
            
            # Detect offset parameter on first page
            if offset == 0:
                m = re.search(r'(jobOffset|projectOffset)=', html)
                if m:
                    new_param = m.group(1)
                    if new_param != offset_param:
                        print(f"  Detected offset parameter: {new_param}")
                        offset_param = new_param
                        index_data["offset_param"] = offset_param
            
            # Parser discovery/generation
            if not index_parser:
                print(f"  No parser found for {domain}. Attempting discovery...")
                index_parser, job_parser = discover_parser(domain, html, base_url)

            if not index_parser and self_improve:  
                create_parser_functions(html, domain)
                index_parser, job_parser = get_parsers_for_domain(domain)

            if force_job_gen and html and offset == 0:
                print(f"  Forcing job parser generation for {domain}...")
                create_parser_functions(html, domain, only_job=True)
                index_parser, job_parser = get_parsers_for_domain(domain)

            if not index_parser:
                print(f"  Error: No parser found or discovered for {domain}. Skipping.")
                break

            job_urls = index_parser(html, base_url)
            
            if not job_urls:
                print("  No more jobs found on index.")
                break
            
            new_job_urls = [url for url in job_urls if url not in seen_job_urls]
            if not new_job_urls:
                print("  No new jobs found on this page. Stopping indexing.")
                break
                
            all_job_urls.extend(new_job_urls)
            seen_job_urls.update(new_job_urls)
            print(f"  Found {len(new_job_urls)} new jobs totalling {len(all_job_urls)}")
            offset += len(job_urls)
            
        except Exception as e:
            print(f"  Error fetching {index_url}: {e}")
            break
            
    # Update index metadata
    now = datetime.now().isoformat()
    index_data["last_crawl"] = now
    
    for url in all_job_urls:
        if url not in index_data["jobs"]:
            index_data["jobs"][url] = {"first_seen": now}
        index_data["jobs"][url]["last_seen"] = now

    with open(index_path, 'w') as f:
        json.dump(index_data, f, indent=2)

    # (2) Scrape each job post
    print(f"  Scraping {len(all_job_urls)} job posts...")
    
    job_count = 0

    for url in all_job_urls:
        cache_key = get_cache_key(url)
        job_file = os.path.join(domain_dir, f"job_{cache_key}.json")
        
        try:
            job_count += 1
            print(f"    Scraping job {job_count}/{len(all_job_urls)}: {url}")
            html, status_code = fetch_url(url)
            
            if status_code == 406:
                print(f"    CRITICAL: Received 406 status for job {url}. Terminating crawl.")
                return True # Signal termination

            if status_code >= 400:
                print(f"    Error: Received status {status_code} for job {url}. Skipping.")
                continue

            if job_parser:
                job_data = job_parser(html, url)
                job_data["url"] = url
                job_data["last_accessed"] = now
                job_data["fields"] = [f for f in job_data["fields"] if f.get("label") and f.get("value")]
                
                with open(job_file, 'w') as f:
                    json.dump(job_data, f, indent=2)
            else:
                print(f"    Error: No job parser for {url}")
                
        except Exception as e:
            print(f"    Error scraping job {url}: {e}")

    # (3) Prepare viewer data for this domain
    summary = persist_domain_data(domain)
    if summary:
        update_global_index(summary)
    
    return False # No termination signaled

def main():
    parser = argparse.ArgumentParser(description="Avature.net Job Crawler")
    parser.add_argument("input_file", nargs="?", help="File with avature.net portal domains (one per line)")
    parser.add_argument("-d", "--domain", help="Single domain to crawl")
    parser.add_argument("--self-improve", action="store_true", help="Attempt to create parsers if none found")
    parser.add_argument("--force-job-gen", action="store_true", help="Force creation of job parser from first index page")
    args = parser.parse_args()
    
    domains = []
    if args.domain:
        domains.extend([clean_domain(d) for d in args.domain.split(",") if d.strip()])
    if args.input_file:
        domains.extend(read_domains_from_file(args.input_file))
            
    if not domains:
        print("Error: No domains provided. Use --domain or specify an input file.")
        parser.print_help()
        return
    
    terminated = False
    for domain in domains:
        if process_domain(domain, self_improve=args.self_improve, force_job_gen=args.force_job_gen):
            terminated = True
            break
    
    if terminated:
        print("Crawling terminated early due to server overload (406).")
    else:
        print("Crawling complete.")

if __name__ == "__main__":
    main()
