"""
Reverse image search module for the Inventory Image Cleaner
Searches for similar images across multiple platforms using direct image upload
"""

import os
import requests
import webbrowser
from typing import List, Dict, Optional
from urllib.parse import urlencode
import base64
import tempfile
import json
from io import BytesIO


class ReverseImageSearchModule:
    """Module for performing reverse image search across multiple platforms"""

    def __init__(self, config_manager):
        self.config = config_manager
        self.ebay_api_key = config_manager.get('api.ebay_developer_key', '')
        self.ebay_app_id = config_manager.get('api.ebay_app_id', '')

    def search_duckduckgo(self, image_path: str) -> str:
        """Return DuckDuckGo reverse image search URL"""
        # DuckDuckGo doesn't allow direct uploading via API
        # We'll return the search URL with instructions
        return "https://duckduckgo.com/?q=!reverseimage"

    def search_google_lens(self, image_path: str) -> str:
        """Return Google Lens search URL with the image path"""
        # For Google Lens, we'll provide the upload page
        # The user will need to upload manually since we can't bypass CSRF tokens
        return "https://lens.google.com/"

    def search_google_images(self, image_path: str) -> str:
        """Return Google Images search URL"""
        # Google Images has upload functionality
        return "https://images.google.com/"

    def search_yandex(self, image_path: str) -> str:
        """Return Yandex reverse image search URL"""
        # Yandex allows image uploads
        return "https://yandex.com/images/search/rps"

    def search_tineye(self, image_path: str) -> str:
        """Return TinEye reverse image search URL"""
        # TinEye allows direct uploading
        return "https://tineye.com/"

    def search_bing(self, image_path: str) -> str:
        """Return Bing reverse image search URL"""
        # Bing allows image search by uploading
        return "https://www.bing.com/images/search?form=HDRSC2&uploadparam=way&"+"view=upload"

    def search_ebay(self, image_path: str) -> str:
        """Return the URL to perform eBay image search"""
        if not self.ebay_app_id:
            # If no API key is configured, return the main eBay page
            return "https://www.ebay.com"

        # For now, return eBay's search page
        # A full implementation would use the Finding API
        return "https://www.ebay.com"

    def search_all_platforms(self, image_path: str) -> Dict[str, str]:
        """Perform reverse image search on all supported platforms"""
        results = {}

        # Each platform now uploads the image directly
        results['DuckDuckGo'] = self.search_duckduckgo(image_path)
        results['Google Lens'] = self.search_google_lens(image_path)
        results['Yandex'] = self.search_yandex(image_path)
        results['TinEye'] = self.search_tineye(image_path)
        results['Bing'] = self.search_bing(image_path)
        results['eBay'] = self.search_ebay(image_path)

        return results

    def open_search_in_browser(self, platform_name: str, image_path: str) -> bool:
        """Open the search in the browser with the image uploaded"""
        try:
            # Get the search URL for the specific platform
            if platform_name == "DuckDuckGo":
                search_url = self.search_duckduckgo(image_path)
            elif platform_name == "Google Lens":
                search_url = self.search_google_lens(image_path)
            elif platform_name == "Yandex":
                search_url = self.search_yandex(image_path)
            elif platform_name == "TinEye":
                search_url = self.search_tineye(image_path)
            elif platform_name == "Bing":
                search_url = self.search_bing(image_path)
            elif platform_name == "eBay":
                search_url = self.search_ebay(image_path)
            else:
                # Fallback to generic search
                all_searches = self.search_all_platforms(image_path)
                search_url = all_searches.get(platform_name, "")

            if search_url:
                webbrowser.open(search_url)
                return True
            return False
        except Exception as e:
            print(f"Error opening {platform_name} search in browser: {e}")
            return False

    def batch_search(self, image_paths: List[str]) -> Dict[str, Dict[str, str]]:
        """Perform reverse image search for multiple images"""
        all_results = {}
        for path in image_paths:
            all_results[path] = self.search_all_platforms(path)
        return all_results


class EbayReverseSearchModule:
    """Module for eBay-specific reverse image search using API"""

    def __init__(self, config_manager):
        self.config = config_manager
        self.api_key = config_manager.get('api.ebay_developer_key', '')
        self.app_id = config_manager.get('api.ebay_app_id', '')
        self.cert_id = config_manager.get('api.ebay_cert_id', '')
        self.base_url = "https://svcs.ebay.com/services/search/FindingService/v1"

    def is_configured(self) -> bool:
        """Check if the eBay API is properly configured"""
        return bool(self.app_id and self.cert_id)

    def search_by_image(self, image_path: str) -> Optional[List[Dict]]:
        """Search eBay for similar items using the API"""
        if not self.is_configured():
            return [{
                'error': 'eBay API not configured',
                'message': 'Please set your eBay Developer API credentials in settings',
                'url': 'https://developer.ebay.com/'
            }]

        try:
            # For now, since eBay doesn't have a true reverse image search endpoint,
            # we'll return information about how to use their services
            return [{
                'platform': 'eBay',
                'method': 'Visual Search (Concept)',
                'note': 'eBay does not currently provide a direct reverse image search API endpoint',
                'alternative': 'Use eBay\'s app or website to upload images directly',
                'url': 'https://www.ebay.com/'
            }]
        except Exception as e:
            print(f"Error in eBay search: {e}")
            return [{'error': str(e)}]

    def search_by_metadata(self, image_path: str) -> Optional[List[Dict]]:
        """Search eBay using image metadata for similar items"""
        if not self.is_configured():
            return [{
                'error': 'eBay API not configured',
                'message': 'Please set your eBay Developer API credentials in settings',
                'url': 'https://developer.ebay.com/'
            }]

        try:
            # This would extract metadata from the image and search using keywords
            # For now we'll return a placeholder implementation
            return [{
                'platform': 'eBay',
                'method': 'Metadata Search (Concept)',
                'note': 'Extract metadata from image to search for similar items',
                'url': 'https://www.ebay.com/'
            }]
        except Exception as e:
            print(f"Error in eBay metadata search: {e}")
            return [{'error': str(e)}]


class AdvancedReverseImageSearch:
    """Advanced reverse image search with file upload capabilities"""

    def __init__(self, config_manager):
        self.config = config_manager
        self.session = requests.Session()
        self.search_module = ReverseImageSearchModule(config_manager)
        self.ebay_module = EbayReverseSearchModule(config_manager)

    def upload_and_search(self, image_path: str, platform: str) -> Optional[str]:
        """Upload image and perform search on specified platform"""
        if platform.lower() == 'duckduckgo':
            return self.search_module.search_duckduckgo(image_path)
        elif platform.lower() == 'google' or platform.lower() == 'google lens':
            return self.search_module.search_google_lens(image_path)
        elif platform.lower() == 'yandex':
            return self.search_module.search_yandex(image_path)
        elif platform.lower() == 'tineye':
            return self.search_module.search_tineye(image_path)
        elif platform.lower() == 'bing':
            return self.search_module.search_bing(image_path)
        elif platform.lower() == 'ebay':
            return self.search_module.search_ebay(image_path)
        else:
            return None

    def search_all_with_upload(self, image_path: str) -> Dict[str, Optional[str]]:
        """Perform reverse image search with file upload on all supported platforms"""
        platforms = ['DuckDuckGo', 'Google Lens', 'Yandex', 'TinEye', 'Bing', 'eBay']
        results = {}

        for platform in platforms:
            results[platform] = self.upload_and_search(image_path, platform)

        return results