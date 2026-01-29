import argparse
import logging
import os
from dotenv import load_dotenv
from sice.discover.discovery import discover_subdomains
from sice.discover.validation import validate_subdomains
from sice.discover.utils import setup_logging, save_subdomains, extract_domain, load_subdomains

logger = logging.getLogger(__name__)

def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Avature Subdomain Discovery and Validation")
    parser.add_argument("--discover-only", action="store_true", help="Only discover subdomains, skip validation")
    parser.add_argument("-o", "--output-file", type=str, help="Output file for valid subdomains (default: stdout)")
    parser.add_argument("--workers", type=int, default=20, help="Number of concurrent validation workers")
    parser.add_argument("--serper-api-key", type=str, help="Serper API Key (or set SERPER_API_KEY env var)")
    parser.add_argument("--input-file", type=str, help="Input file with domains or URLs (one per line)")
    parser.add_argument("--sources", nargs='+', choices=['crtsh', 'serper', 'file'], help="Discovery sources to use")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    args = parser.parse_args()
    setup_logging(logging.DEBUG if args.debug else logging.INFO)

    if args.serper_api_key:
        os.environ["SERPER_API_KEY"] = args.serper_api_key

    # Discovery phase
    sources = args.sources
    if sources is None:
        if args.input_file:
            sources = ['crtsh', 'serper', 'file']
        else:
            sources = ['crtsh', 'serper']

    subdomains = discover_subdomains(
        domain="avature.net", 
        sources=sources, 
        input_file=args.input_file
    )
    
    if not subdomains:
        logger.warning("No subdomains discovered from any source.")
    
    if not args.discover_only:
        # Validation phase
        valid_results = validate_subdomains(subdomains, max_workers=args.workers)
        subdomains = [res['subdomain'] for res in valid_results]

    # Export results
    save_subdomains(args.output_file, subdomains)
    
    if args.output_file:
        logger.info(f"Final list saved to {args.output_file}")

    if not args.discover_only:
        logger.info(f"Successfully identified {len(subdomains)} valid portals.")
    else:
        logger.info(f"Discovery complete. Discovered {len(subdomains)} subdomains.")

if __name__ == "__main__":
    main()
