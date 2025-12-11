#!/usr/bin/env python3
"""
Simple HTTP Server for Demo Sites

Serves the demo sites on localhost for testing flows.

Usage:
    python scripts/serve_demo.py
    python scripts/serve_demo.py --port 8080
    python scripts/serve_demo.py --site auth_site
"""

import argparse
import http.server
import socketserver
from pathlib import Path
import webbrowser


class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler to serve from demo_sites directory"""
    
    def __init__(self, *args, site_name='auth_site', **kwargs):
        self.site_name = site_name
        super().__init__(*args, directory=f'demo_sites/{site_name}', **kwargs)
    
    def end_headers(self):
        # Add headers to prevent caching during development
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Expires', '0')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description='Serve demo sites for FlowAgent testing')
    parser.add_argument('--port', '-p', type=int, default=8000, help='Port to serve on (default: 8000)')
    parser.add_argument('--site', '-s', default='auth_site', help='Site to serve (default: auth_site)')
    parser.add_argument('--no-browser', action='store_true', help='Do not open browser automatically')
    
    args = parser.parse_args()
    
    # Check if site exists
    site_path = Path(f'demo_sites/{args.site}')
    if not site_path.exists():
        print(f"❌ Site not found: {site_path}")
        print(f"   Available sites: {', '.join([d.name for d in Path('demo_sites').iterdir() if d.is_dir()])}")
        return 1
    
    # Create handler with site name
    def handler(*handler_args, **handler_kwargs):
        return CustomHTTPRequestHandler(*handler_args, site_name=args.site, **handler_kwargs)
    
    # Start server
    with socketserver.TCPServer(("", args.port), handler) as httpd:
        url = f"http://localhost:{args.port}/login.html"
        
        print(f"🚀 Serving {args.site} at http://localhost:{args.port}")
        print(f"📁 Directory: {site_path.absolute()}")
        print(f"🌐 Open: {url}")
        print(f"\nPress Ctrl+C to stop the server\n")
        
        # Open browser
        if not args.no_browser:
            webbrowser.open(url)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\n👋 Server stopped")
            return 0


if __name__ == '__main__':
    exit(main())
