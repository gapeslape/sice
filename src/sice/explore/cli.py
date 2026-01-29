#!/usr/bin/env python3
import os
import http.server
import socketserver
import socket
import sys
import argparse
import webbrowser
import threading
import time

DIRECTORY = "sites"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

class ReuseAddrTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

def open_browser(port):
    """Wait for the server to start and then open the browser."""
    time.sleep(1)  # Give the server a moment to start
    url = f"http://localhost:{port}"
    print(f"Opening browser at {url}")
    webbrowser.open(url)

def main():
    parser = argparse.ArgumentParser(description="Serve crawler results.")
    parser.add_argument("--port", type=int, default=8000, help="Port to serve on (default: 8000)")
    args = parser.parse_args()

    port = args.port

    if not os.path.exists(DIRECTORY):
        print(f"Error: Directory '{DIRECTORY}' not found.")
        sys.exit(1)

    print(f"Serving results at http://localhost:{port}")
    print(f"Serving from directory: {os.path.abspath(DIRECTORY)}")
    
    # Start browser opening in a separate thread
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()

    try:
        with ReuseAddrTCPServer(("", port), Handler) as httpd:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nShutting down server.")
                httpd.shutdown()
    except OSError as e:
        if e.errno == 48:
            print(f"Error: Port {port} is already in use.")
            print(f"Try running with a different port: webex --port {port + 1}")
        else:
            raise

if __name__ == "__main__":
    main()
