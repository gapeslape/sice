import os
import importlib.util
import sys

# Add the parsers directory to sys.path to allow importing from it
PARSERS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parsers")

def load_module_from_path(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
        return module
    except Exception as e:
        print(f"  Error loading module {module_name} from {file_path}: {e}")
        return None

def get_parsers_for_domain(domain):
    """
    Tries to load parser functions for the given domain.
    If not found, tries to discover a matching parser from other domains.
    """
    domain_parsers_dir = os.path.join(PARSERS_DIR, domain)
    
    index_parser = None
    job_parser = None

    # 1. Try loading from domain-specific folder
    if os.path.exists(domain_parsers_dir):
        index_path = os.path.join(domain_parsers_dir, "index.py")
        job_path = os.path.join(domain_parsers_dir, "job.py")
        
        if os.path.exists(index_path):
            idx_mod = load_module_from_path(f"{domain}.index", index_path)
            index_parser = getattr(idx_mod, "parse_index_page", None)
            
        if os.path.exists(job_path):
            job_mod = load_module_from_path(f"{domain}.job", job_path)
            job_parser = getattr(job_mod, "parse_job_page", None)

    if index_parser and job_parser:
        return index_parser, job_parser

    # 2. If not found, implement discovery (will be called from main if index_parser is None)
    return index_parser, job_parser

def discover_parser(domain, html_sample, base_url):
    """
    Evaluates all existing parsers against a sample HTML to find a match.
    If found, creates a symlink.
    """
    if not os.path.exists(PARSERS_DIR):
        return None, None

    for existing_site in os.listdir(PARSERS_DIR):
        site_path = os.path.join(PARSERS_DIR, existing_site)
        if not os.path.isdir(site_path) or existing_site == domain:
            continue
            
        index_path = os.path.join(site_path, "index.py")
        if not os.path.exists(index_path):
            continue
            
        try:
            # We use a temporary module name to avoid collisions during discovery
            idx_mod = load_module_from_path(f"discover.{existing_site}.index", index_path)
            test_parser = getattr(idx_mod, "parse_index_page", None)
            
            if test_parser:
                results = test_parser(html_sample, base_url)
                if results and len(results) > 0:
                    # Found a match! Create a symbolic link
                    print(f"  Discovery: Found matching parser in {existing_site}. Creating symlink...")
                    target_dir = os.path.join(PARSERS_DIR, domain)
                    os.makedirs(target_dir, exist_ok=True)
                    
                    # Create symlinks for both index.py and job.py if they exist
                    for filename in ["index.py", "job.py"]:
                        src = os.path.join(site_path, filename)
                        dst = os.path.join(target_dir, filename)
                        if os.path.exists(src) and not os.path.exists(dst):
                            os.symlink(os.path.abspath(src), dst)
                    
                    # Now load the newly linked parsers
                    return get_parsers_for_domain(domain)
        except Exception as e:
            # print(f"  Discovery: Error testing {existing_site}: {e}")
            continue
            
    return None, None
