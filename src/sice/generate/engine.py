import os
import re
import subprocess
import importlib.util
from pathlib import Path
from sice.utils.cache import fetch_url
from sice.utils.domains import clean_domain

def run_gemini_generation(prompt_file, output_file, example_html_file=None, html_content=None):
    """
    Runs gemini command and saves output.
    """
    if example_html_file and html_content:
        # Ensure tmp directory exists
        os.makedirs(os.path.dirname(example_html_file), exist_ok=True)
        with open(example_html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

    print(f"  Self-Improvement: Generating {output_file.name} using {prompt_file}...")
    try:
        command = f"cat {prompt_file} | gemini -m gemini-3-flash-preview"
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        
        stdout = result.stdout
        
        # Strip markdown code blocks if present
        if "```python" in stdout:
            stdout = stdout.split("```python")[1].split("```")[0].strip()
        elif "```" in stdout:
            # Find the largest block if there are multiple
            parts = stdout.split("```")
            if len(parts) >= 3:
                # Use the second part (between first and second ```)
                # or find the one that looks most like python
                stdout = parts[1].strip()
                # If first word is skip-word (like 'python' or 'py'), remove it
                if stdout.startswith("python"):
                    stdout = stdout[6:].strip()
                elif stdout.startswith("py"):
                    stdout = stdout[2:].strip()
        
        # Final safety: If it still contains "I will" or other common agent preamble, 
        # and we see a 'def ', try to extract from 'def ' onwards
        if "def " in stdout and (stdout.strip().startswith("I ") or "```" not in result.stdout):
             match = re.search(r'(def\s+.*)', stdout, re.DOTALL)
             if match:
                 stdout = match.group(1)

        # If the output file is a symbolic link, remove it first to avoid overwriting the target
        if output_file.is_symlink():
            print(f"  Self-Improvement: Removing symlink {output_file} before writing new parser.")
            output_file.unlink()

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(stdout)
            
        print(f"  Self-Improvement: Saved parser to {output_file}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Error running gemini command: {e}")
        if e.stderr:
            print(f"Command stderr: {e.stderr}")
        return False

def load_function_from_file(file_path, function_name):
    spec = importlib.util.spec_from_file_location("dynamic_parser", file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, function_name)

def create_parser_functions(html, domain, only_job=False):
    """
    Creates per-domain specific parser files (index and job) using gemini.
    """
    print(f"  Self-Improvement: Triggered 'create_parser_function' for {domain}")
    
    # Normalize domain and get base_url
    domain = clean_domain(domain)
    base_url = f"https://{domain}"

    # Define base paths
    current_file_path = Path(__file__).resolve()
    generate_dir = current_file_path.parent
    # Parsers are in src/sice/crawl/parsers
    # Project structure: src/sice/generate/engine.py
    # crawl/parsers is src/sice/crawl/parsers
    parser_root = generate_dir.parent / 'crawl' / 'parsers'
    parser_dir = parser_root / domain
    parser_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate Index Parser
    index_parser_path = parser_dir / 'index.py'
    
    should_generate_index = not only_job
    
    if not should_generate_index:
        # Verification: check if existing index parser actually finds anything
        try:
            if not index_parser_path.exists():
                print(f"  Self-Improvement: index.py not found for {domain}, must generate it first.")
                should_generate_index = True
            else:
                parse_index_page = load_function_from_file(index_parser_path, 'parse_index_page')
                job_urls = parse_index_page(html, base_url)
                if not job_urls:
                    print(f"  Self-Improvement: Existing index parser for {domain} returned no URLs. Falling back to re-generating index parser.")
                    should_generate_index = True
        except Exception as e:
            print(f"  Self-Improvement: Error testing existing index parser for {domain}: {e}. Re-generating.")
            should_generate_index = True

    if should_generate_index:
        prompt_file = generate_dir / 'si_index_page.md'
        success = run_gemini_generation(str(prompt_file), index_parser_path, 'tmp/example_index.html', html)
    else:
        success = True # We know it was successful because we tested it above

    if success:
        
        # 2. Load the generated index parser
        try:
            parse_index_page = load_function_from_file(index_parser_path, 'parse_index_page')
            
            # 3. Use it to get job URLs
            job_urls = parse_index_page(html, base_url)
            if not job_urls:
                print(f"  Self-Improvement: No job URLs found on index page for {domain}")
                return
            
            first_job_url = job_urls[0]
            print(f"  Self-Improvement: Found {len(job_urls)} jobs. Fetching first job: {first_job_url}")
            
            # 4. Fetch the first job and save it to example_job.html
            job_html, status_code = fetch_url(first_job_url)
            if not job_html:
                print(f"  Self-Improvement: Could not fetch content for {first_job_url}")
                return
            
            # 5. Generate Job Parser
            job_parser_path = parser_dir / 'job.py'
            prompt_file = generate_dir / 'si_job_page.md'
            run_gemini_generation(str(prompt_file), job_parser_path, 'tmp/example_job.html', job_html)
            
        except Exception as e:
            print(f"  Self-Improvement: Error during job parser generation for {domain}: {e}")
