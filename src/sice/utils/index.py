import os 
import json

from sice.utils.cache import get_cache_key

SITES_DIR = "./sites"

def persist_domain_data(domain, sites_dir=SITES_DIR):
    """Creates jobs_list.json for a single domain and returns its summary."""
    domain_path = os.path.join(sites_dir, domain)
    index_path = os.path.join(domain_path, "index.json")
    if not os.path.exists(index_path):
        return None
        
    print(f"  Preparing viewer data for: {domain}")
    
    with open(index_path, 'r') as f:
        domain_index = json.load(f)
        
    jobs_list = []
    for job_url, meta in domain_index.get("jobs", {}).items():
        cache_key = get_cache_key(job_url)
        job_file = f"job_{cache_key}.json"
        job_path = os.path.join(domain_path, job_file)
        
        job_summary = {
            "url": job_url,
            "cache_key": cache_key,
            "first_seen": meta.get("first_seen"),
            "last_seen": meta.get("last_seen"),
            "title": "Unknown Title",
            "location": "Unknown Location"
        }
        
        if os.path.exists(job_path):
            try:
                with open(job_path, 'r') as f_job:
                    job_data = json.load(f_job)
                    job_summary["title"] = job_data.get("title", "No Title")
                    
                    location = job_data.get("location")
                    if not location or location == "No Location":
                        fields = job_data.get("fields", [])
                        for fld in fields:
                            if fld.get("label", "").lower() == "location":
                                location = fld.get("value")
                                break
                    job_summary["location"] = location or "No Location"
            except Exception as e:
                print(f"    Error reading {job_file}: {e}")
        
        jobs_list.append(job_summary)
        
    with open(os.path.join(domain_path, "jobs_list.json"), 'w') as f:
        json.dump(jobs_list, f, indent=2)
        
    return {
        "domain": domain,
        "last_crawl": domain_index.get("last_crawl"),
        "job_count": len(jobs_list),
        "offset_param": domain_index.get("offset_param", "jobOffset"),
        "index_status": domain_index.get("index_status"),
        "index_url": domain_index.get("index_url")
    }

def update_global_index(domain_summary, sites_dir=SITES_DIR):
    """Incrementally updates the top-level index.json."""
    index_path = os.path.join(sites_dir, "index.json")
    if not os.path.exists(sites_dir):
        os.makedirs(sites_dir)

    if os.path.exists(index_path):
        try:
            with open(index_path, 'r') as f:
                data = json.load(f)
        except (json.JSONDecodeError, ValueError):
            data = {"domains": []}
    else:
        data = {"domains": []}
        
    found = False
    for i, d in enumerate(data.get("domains", [])):
        if d.get("domain") == domain_summary["domain"]:
            data["domains"][i] = domain_summary
            found = True
            break
    if not found:
        if "domains" not in data:
            data["domains"] = []
        data["domains"].append(domain_summary)
        
    data["domains"].sort(key=lambda x: x.get("domain", ""))
    
    temp_path = index_path + ".tmp"
    with open(temp_path, 'w') as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, index_path)
