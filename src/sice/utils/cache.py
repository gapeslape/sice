import os
import hashlib
import requests
import json

CACHE_DIR = "./cache"
TEMPORARY_HTTP_FAILURE_CODES = {406}

def get_cache_key(url):
    """Generates a unique cache key based on the URL."""
    return hashlib.md5(url.encode('utf-8')).hexdigest()

def get_cache_path(url, extension=".json"):
    """Returns the absolute path for a cached URL with the given extension."""
    key = get_cache_key(url)
    return os.path.join(CACHE_DIR, f"{key}{extension}")

def get_from_cache(url):
    """Reads content from the cache if it exists."""
    json_path = get_cache_path(url, ".json")
    html_path = get_cache_path(url, ".html")
    
    if os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
            
        # Try to load HTML content if it exists
        if os.path.exists(html_path):
            with open(html_path, 'r', encoding='utf-8') as f:
                cache_data["content"] = f.read()
        
        return cache_data
    return None

def save_to_cache(url, content, status_code=200):
    """Saves content and status code to the cache."""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)
        
    json_path = get_cache_path(url, ".json")
    html_path = get_cache_path(url, ".html")
    
    # Save metadata to .json
    cache_data = {
        "url": url,
        "status_code": status_code
    }
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(cache_data, f, indent=2)
        
    # Save content to .html
    if content:
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(content)

def clear_cache(url):
    """Removes the cache entry for a given URL."""
    json_path = get_cache_path(url, ".json")
    html_path = get_cache_path(url, ".html")
    
    if os.path.exists(json_path):
        os.remove(json_path)
    if os.path.exists(html_path):
        os.remove(html_path)

def fetch_url(url):
    """Fetches a URL, using the cache if available."""
    cache_data = get_from_cache(url)
    if cache_data:
        status_code = cache_data.get("status_code", 200)
        if status_code not in TEMPORARY_HTTP_FAILURE_CODES:
            return cache_data.get("content"), status_code
    
    try:
        response = requests.get(url)
        # We consider 404 and other 4xx errors as permanent enough to cache
        if response.status_code not in TEMPORARY_HTTP_FAILURE_CODES:
            save_to_cache(url, response.text, response.status_code)
            
        return response.text, response.status_code
            
        
    except requests.exceptions.RequestException as e:
        # If it's a 404 handled above, it already raised. 
        # Here we catch other connection issues which might NOT be permanent.
        if return_status and hasattr(e, 'response') and e.response is not None:
            return None, e.response.status_code
        raise e

if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Get the cache path for a given URL.")
    parser.add_argument("url", help="The URL to look up in the cache.")
    
    args = parser.parse_args()
    
    # Get the absolute path to the .html cache file
    html_path = os.path.abspath(get_cache_path(args.url, ".html"))
    print(html_path)
