import json
import time
import logging
import requests
import re
from urllib.parse import urlparse, urljoin, quote
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from fake_useragent import UserAgent
from bs4 import BeautifulSoup

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    config = {}

# Set up logging
logging.basicConfig(
    level=getattr(logging, config.get('logging', {}).get('level', 'INFO')),
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=config.get('logging', {}).get('file', 'scraper.log')
)
logger = logging.getLogger(__name__)

class CompanySearchEngine:
    """Advanced company search and URL generation engine"""

    def __init__(self, progress_callback=None):
        self.ua = UserAgent()
        self.driver = None
        self.progress_callback = progress_callback
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def update_progress(self, step, message, percentage=None):
        if self.progress_callback:
            self.progress_callback(step, message, percentage)
        logger.info(f"Progress: {step} - {message}")

    def normalize_company_name(self, company_name):
        """Normalize company name for better search results"""
        # Remove common suffixes and clean up
        name = company_name.strip()

        # Remove legal entities
        name = re.sub(r'\s+(?:Inc|LLC|Ltd|Corp|Corporation|Company|Co|GmbH|AG|SA|SAS|BV|NV|PLC|Ltd|Limited)\.?\s*$', '', name, flags=re.IGNORECASE)

        # Remove special characters but keep spaces and hyphens
        name = re.sub(r'[^\w\s\-]', '', name)

        # Convert to lowercase for processing
        name_lower = name.lower()

        # Handle special cases
        replacements = {
            'google': 'google',
            'facebook': 'meta',
            'alphabet': 'google',
            'amazon web services': 'amazon',
            'aws': 'amazon',
            'microsoft': 'microsoft',
            'apple': 'apple',
            'tesla': 'tesla',
            'netflix': 'netflix',
            'uber': 'uber',
            'lyft': 'lyft',
            'airbnb': 'airbnb',
            'spotify': 'spotify',
            'twitter': 'x',
            'x corp': 'x',
            'snapchat': 'snap',
            'tiktok': 'tiktok',
            'instagram': 'meta',
            'whatsapp': 'meta'
        }

        for old, new in replacements.items():
            if old in name_lower:
                name = new
                break

        return name.strip()

    def generate_search_urls(self, company_name):
        """Generate search URLs for different platforms"""
        normalized_name = self.normalize_company_name(company_name)
        encoded_name = quote(normalized_name)

        urls = {
            'linkedin': f"https://www.linkedin.com/company/{normalized_name.lower().replace(' ', '-')}",
            'wikipedia': f"https://en.wikipedia.org/wiki/{normalized_name.replace(' ', '_')}",
            'crunchbase': f"https://crunchbase.com/organization/{normalized_name.lower().replace(' ', '-')}",
            'angellist': f"https://angel.co/company/{normalized_name.lower().replace(' ', '-')}",
            'producthunt': f"https://www.producthunt.com/search?q={encoded_name}",
            'glassdoor': f"https://www.glassdoor.com/Reviews/{normalized_name.replace(' ', '-')}-reviews-SRCH_KE0,{len(normalized_name)}.htm",
            'indeed': f"https://www.indeed.com/cmp/{normalized_name.replace(' ', '-')}",
            'builtin': f"https://builtin.com/company/{normalized_name.lower().replace(' ', '-')}",
            'levels_fyi': f"https://www.levels.fyi/companies/{normalized_name.lower().replace(' ', '-')}/salaries",
            'craft_co': f"https://craft.co/search?q={encoded_name}",
            'owler': f"https://www.owler.com/company/{normalized_name.lower().replace(' ', '-')}",
            'zoominfo': f"https://www.zoominfo.com/c/{normalized_name.replace(' ', '-')}/0",
            'rocketreach': f"https://rocketreach.co/search?q={encoded_name}",
            'hunter_io': f"https://hunter.io/search/{normalized_name}",
            'clearbit': f"https://clearbit.com/company/{normalized_name.lower().replace(' ', '-')}",
            'fullcontact': f"https://www.fullcontact.com/company/{normalized_name.lower().replace(' ', '-')}",
            'datanyze': f"https://www.datanyze.com/company-search/{encoded_name}",
            'builtwith': f"https://builtwith.com/{normalized_name}",
            'wappalyzer': f"https://www.wappalyzer.com/lookup/{normalized_name}",
            'similarweb': f"https://www.similarweb.com/website/{normalized_name}.com",
            'app_store': f"https://apps.apple.com/us/app/{normalized_name.replace(' ', '-')}/id",
            'play_store': f"https://play.google.com/store/search?q={encoded_name}&c=apps",
            'github': f"https://github.com/{normalized_name}",
            'stackoverflow': f"https://stackoverflow.com/jobs/companies?q={encoded_name}",
            'yelp': f"https://www.yelp.com/biz/{normalized_name.lower().replace(' ', '-')}",
            'bbb': f"https://www.bbb.org/search?find_country=USA&find_text={encoded_name}&find_type=Category&page=1"
        }

        return urls

    def search_google_for_company(self, company_name):
        """Search Google to find official company website and additional URLs"""
        self.update_progress("google_search", f"Searching Google for {company_name}", 10)

        try:
            search_query = f'"{company_name}" official website'
            google_url = f"https://www.google.com/search?q={quote(search_query)}&num=10"

            # Use requests for Google search to avoid bot detection
            response = self.session.get(google_url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            urls = []

            # Extract URLs from search results
            for link in soup.find_all('a', href=True):
                href = link['href']
                if href.startswith('/url?q='):
                    actual_url = href.split('/url?q=')[1].split('&')[0]
                    if actual_url.startswith('http') and not any(skip in actual_url.lower() for skip in [
                        'google', 'youtube', 'facebook', 'twitter', 'linkedin', 'instagram',
                        'wikipedia', 'crunchbase', 'angellist', 'producthunt'
                    ]):
                        urls.append(actual_url)

            # Filter and prioritize official websites
            official_urls = []
            for url in urls[:5]:  # Take top 5 results
                parsed = urlparse(url)
                domain = parsed.netloc.lower()

                # Skip social media and directories
                if not any(skip in domain for skip in ['facebook.com', 'twitter.com', 'linkedin.com',
                                                     'instagram.com', 'youtube.com', 'wikipedia.org']):
                    official_urls.append(url)

            return official_urls[:3]  # Return top 3 official URLs

        except Exception as e:
            logger.warning(f"Google search failed: {e}")
            return []

    def validate_company_urls(self, urls_dict):
        """Validate which URLs actually exist and return company data"""
        self.update_progress("url_validation", "Validating company URLs", 20)

        valid_urls = {}

        for platform, url in urls_dict.items():
            try:
                # Quick HEAD request to check if URL exists
                response = self.session.head(url, timeout=5, allow_redirects=True)
                if response.status_code == 200:
                    valid_urls[platform] = url
                    logger.info(f"Valid URL found: {platform} - {url}")
                else:
                    logger.debug(f"Invalid URL: {platform} - {url} (Status: {response.status_code})")

            except Exception as e:
                logger.debug(f"URL validation failed for {platform}: {e}")
                continue

        return valid_urls

    def find_company_website(self, company_name):
        """Find the official company website using multiple methods"""
        self.update_progress("website_search", f"Finding official website for {company_name}", 30)

        # Method 1: Try common domain patterns
        normalized = self.normalize_company_name(company_name).lower()
        common_domains = [
            f"https://www.{normalized}.com",
            f"https://www.{normalized}.co",
            f"https://{normalized}.com",
            f"https://{normalized}.co",
            f"https://{normalized}.io",
            f"https://{normalized}.ai",
            f"https://{normalized}.app"
        ]

        for domain in common_domains:
            try:
                response = self.session.head(domain, timeout=3)
                if response.status_code == 200:
                    return domain
            except:
                continue

        # Method 2: Google search
        google_results = self.search_google_for_company(company_name)
        if google_results:
            return google_results[0]

        return None

    def comprehensive_company_search(self, company_name):
        """Perform comprehensive search for company across all platforms"""
        self.update_progress("comprehensive_search", f"Starting comprehensive search for {company_name}", 0)

        # Generate all possible URLs
        search_urls = self.generate_search_urls(company_name)

        # Validate URLs
        valid_urls = self.validate_company_urls(search_urls)

        # Find official website
        official_website = self.find_company_website(company_name)
        if official_website:
            valid_urls['official_website'] = official_website

        # Create result object
        result = {
            'company_name': company_name,
            'normalized_name': self.normalize_company_name(company_name),
            'search_timestamp': time.time(),
            'urls': valid_urls,
            'data_sources': list(valid_urls.keys()),
            'confidence_score': len(valid_urls) / len(search_urls) * 100
        }

        self.update_progress("search_complete", f"Found {len(valid_urls)} valid URLs for {company_name}", 100)

        return result

    def get_company_data_sources(self, company_name):
        """Get all available data sources for a company"""
        search_result = self.comprehensive_company_search(company_name)

        data_sources = {
            'linkedin': search_result['urls'].get('linkedin'),
            'wikipedia': search_result['urls'].get('wikipedia'),
            'company_website': search_result['urls'].get('official_website'),
            'crunchbase': search_result['urls'].get('crunchbase'),
            'angellist': search_result['urls'].get('angellist'),
            'producthunt': search_result['urls'].get('producthunt'),
            'glassdoor': search_result['urls'].get('glassdoor'),
            'additional_sources': {
                'indeed': search_result['urls'].get('indeed'),
                'builtin': search_result['urls'].get('builtin'),
                'levels_fyi': search_result['urls'].get('levels_fyi'),
                'craft_co': search_result['urls'].get('craft_co'),
                'owler': search_result['urls'].get('owler'),
                'zoominfo': search_result['urls'].get('zoominfo'),
                'rocketreach': search_result['urls'].get('rocketreach'),
                'hunter_io': search_result['urls'].get('hunter_io'),
                'clearbit': search_result['urls'].get('clearbit'),
                'fullcontact': search_result['urls'].get('fullcontact'),
                'datanyze': search_result['urls'].get('datanyze'),
                'builtwith': search_result['urls'].get('builtwith'),
                'wappalyzer': search_result['urls'].get('wappalyzer'),
                'similarweb': search_result['urls'].get('similarweb'),
                'app_store': search_result['urls'].get('app_store'),
                'play_store': search_result['urls'].get('play_store'),
                'github': search_result['urls'].get('github'),
                'stackoverflow': search_result['urls'].get('stackoverflow'),
                'yelp': search_result['urls'].get('yelp'),
                'bbb': search_result['urls'].get('bbb')
            }
        }

        return data_sources

def search_company_sources(company_name, progress_callback=None):
    """Wrapper function for company search"""
    search_engine = CompanySearchEngine(progress_callback)
    return search_engine.get_company_data_sources(company_name)

if __name__ == "__main__":
    # Test the search engine
    test_companies = ["OpenAI", "Tesla", "Stripe", "Notion"]

    for company in test_companies:
        print(f"\nSearching for {company}...")
        try:
            result = search_company_sources(company)
            print(f"Found sources: {list(result.keys())}")
            if result.get('company_website'):
                print(f"Official website: {result['company_website']}")
        except Exception as e:
            print(f"Error searching {company}: {e}")
        time.sleep(1)
