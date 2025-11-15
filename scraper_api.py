import json
import time
import logging
import requests
from urllib.parse import urlparse, urljoin
import re

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    print("Warning: config.json not found, using default settings")
    config = {
        "api": {
            "crunchbase_api_key": "YOUR_CRUNCHBASE_API_KEY",
            "base_url": "https://api.crunchbase.com/api/v4/",
            "rate_limit_delay": 1,
            "max_retries": 3,
            "timeout": 30
        }
    }

# Set up logging
logging.basicConfig(
    level=getattr(logging, config.get('logging', {}).get('level', 'INFO')),
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=config.get('logging', {}).get('file', 'scraper.log')
)
logger = logging.getLogger(__name__)

class CrunchbaseAPIScraper:
    def __init__(self, progress_callback=None):
        self.progress_callback = progress_callback
        self.api_config = config.get('api', {})
        self.api_key = self.api_config.get('crunchbase_api_key', 'YOUR_CRUNCHBASE_API_KEY')
        self.base_url = self.api_config.get('base_url', 'https://api.crunchbase.com/api/v4/')

        # Check if API key is configured
        if self.api_key == 'YOUR_CRUNCHBASE_API_KEY' or not self.api_key:
            raise ValueError("Crunchbase API key not configured. Please update 'crunchbase_api_key' in config.json with a valid API key.")

        self.session = requests.Session()

        # Set up session headers
        self.session.headers.update({
            'X-cb-user-key': self.api_key,
            'Accept': 'application/json',
            'User-Agent': 'Crunchbase-API-Client/1.0'
        })

    def update_progress(self, step, message, percentage=None):
        """Update progress through callback if available"""
        if self.progress_callback:
            self.progress_callback(step, message, percentage)
        logger.info(f"Progress: {step} - {message}")

    def make_api_request(self, endpoint, params=None, retries=None):
        """Make API request with retry logic"""
        if retries is None:
            retries = self.api_config.get('max_retries', 3)

        url = urljoin(self.base_url, endpoint)

        for attempt in range(retries):
            try:
                self.update_progress("api_request", f"Making API request to {endpoint}", 10)

                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.api_config.get('timeout', 30)
                )

                # Check rate limit
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 60))
                    self.update_progress("rate_limit", f"Rate limited, waiting {retry_after} seconds", 5)
                    time.sleep(retry_after)
                    continue

                response.raise_for_status()

                # Rate limiting delay
                time.sleep(self.api_config.get('rate_limit_delay', 1))

                return response.json()

            except requests.exceptions.RequestException as e:
                logger.warning(f"API request failed (attempt {attempt + 1}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    raise e

        return None

    def extract_company_slug(self, url):
        """Extract company slug from Crunchbase URL"""
        parsed = urlparse(url)
        path_parts = parsed.path.strip('/').split('/')

        # Handle different URL formats
        if 'organization' in path_parts:
            org_index = path_parts.index('organization')
            if org_index + 1 < len(path_parts):
                return path_parts[org_index + 1]

        # Try regex pattern
        match = re.search(r'/organization/([^/?]+)', url)
        if match:
            return match.group(1)

        return None

    def get_organization_data(self, company_slug):
        """Get organization data from Crunchbase API"""
        self.update_progress("fetch_org", f"Fetching organization data for {company_slug}", 20)

        endpoint = f"entities/organizations/{company_slug}"
        params = {
            'field_ids': [
                'name',
                'description',
                'short_description',
                'location_identifiers',
                'headquarters',
                'founded_on',
                'num_employees_enum',
                'homepage_url',
                'linkedin',
                'twitter',
                'facebook',
                'contact_email',
                'categories',
                'funding_total',
                'last_funding_type',
                'last_funding_at',
                'num_funding_rounds',
                'ipo_status',
                'acquired_by',
                'acquired_on',
                'status'
            ]
        }

        # Convert field_ids to comma-separated string
        params['field_ids'] = ','.join(params['field_ids'])

        response = self.make_api_request(endpoint, params)

        if response and 'properties' in response:
            return response['properties']

        return None

    def get_funding_rounds(self, company_slug):
        """Get funding rounds data"""
        self.update_progress("fetch_funding", f"Fetching funding data for {company_slug}", 40)

        endpoint = f"entities/organizations/{company_slug}/funding_rounds"
        params = {
            'field_ids': [
                'announced_on',
                'money_raised',
                'money_raised_currency_code',
                'funding_type',
                'series',
                'investor_identifiers'
            ],
            'order': 'announced_on DESC',
            'limit': 10
        }

        # Convert field_ids to comma-separated string
        params['field_ids'] = ','.join(params['field_ids'])

        response = self.make_api_request(endpoint, params)

        if response and 'entities' in response:
            return response['entities']

        return []

    def get_investors(self, company_slug):
        """Get investors data"""
        self.update_progress("fetch_investors", f"Fetching investors data for {company_slug}", 60)

        endpoint = f"entities/organizations/{company_slug}/investors"
        params = {
            'field_ids': [
                'name',
                'type',
                'location_identifiers',
                'description'
            ],
            'limit': 20
        }

        # Convert field_ids to comma-separated string
        params['field_ids'] = ','.join(params['field_ids'])

        response = self.make_api_request(endpoint, params)

        if response and 'entities' in response:
            return response['entities']

        return []

    def get_team_members(self, company_slug):
        """Get team members data"""
        self.update_progress("fetch_team", f"Fetching team data for {company_slug}", 70)

        endpoint = f"entities/organizations/{company_slug}/team"
        params = {
            'field_ids': [
                'name',
                'title',
                'linkedin',
                'started_on'
            ],
            'relationship': 'current',
            'limit': 10
        }

        # Convert field_ids to comma-separated string
        params['field_ids'] = ','.join(params['field_ids'])

        response = self.make_api_request(endpoint, params)

        if response and 'entities' in response:
            return response['entities']

        return []

    def get_news(self, company_slug):
        """Get news data"""
        self.update_progress("fetch_news", f"Fetching news data for {company_slug}", 80)

        endpoint = f"entities/organizations/{company_slug}/news"
        params = {
            'field_ids': [
                'title',
                'author',
                'posted_on',
                'url'
            ],
            'limit': 5
        }

        # Convert field_ids to comma-separated string
        params['field_ids'] = ','.join(params['field_ids'])

        response = self.make_api_request(endpoint, params)

        if response and 'entities' in response:
            return response['entities']

        return []

    def format_funding_details(self, funding_rounds):
        """Format funding rounds into readable string"""
        if not funding_rounds:
            return 'N/A'

        details = []
        for round_data in funding_rounds[:5]:  # Limit to 5 most recent
            if 'properties' in round_data:
                props = round_data['properties']
                round_info = []

                # Series/Type
                series = props.get('series', props.get('funding_type', ''))
                if series:
                    round_info.append(series)

                # Amount
                amount = props.get('money_raised', '')
                currency = props.get('money_raised_currency_code', 'USD')
                if amount:
                    round_info.append(f"${amount} {currency}")

                # Date
                date = props.get('announced_on', '')
                if date:
                    round_info.append(date)

                if round_info:
                    details.append(' - '.join(round_info))

        return '; '.join(details) if details else 'N/A'

    def format_investors(self, investors):
        """Format investors into readable string"""
        if not investors:
            return 'N/A'

        investor_names = []
        for investor in investors[:10]:  # Limit to 10 investors
            if 'properties' in investor:
                name = investor['properties'].get('name', '')
                if name:
                    investor_names.append(name)

        return '; '.join(investor_names) if investor_names else 'N/A'

    def format_team_members(self, team_members):
        """Format team members into readable string"""
        if not team_members:
            return 'N/A'

        members = []
        for member in team_members[:8]:  # Limit to 8 members
            if 'properties' in member:
                props = member['properties']
                name = props.get('name', '')
                title = props.get('title', '')
                if name and title:
                    members.append(f"{name} ({title})")
                elif name:
                    members.append(name)

        return '; '.join(members) if members else 'N/A'

    def format_news(self, news_items):
        """Format news into readable string"""
        if not news_items:
            return 'N/A'

        news_list = []
        for news in news_items[:5]:  # Limit to 5 news items
            if 'properties' in news:
                props = news['properties']
                title = props.get('title', '')
                date = props.get('posted_on', '')
                if title:
                    if date:
                        news_list.append(f"{title} ({date})")
                    else:
                        news_list.append(title)

        return '; '.join(news_list) if news_list else 'N/A'

    def scrape_company_api(self, url):
        """Main API scraping function"""
        self.update_progress("start", f"Starting API scrape for {url}", 0)

        # Extract company slug from URL
        company_slug = self.extract_company_slug(url)
        if not company_slug:
            self.update_progress("error", "Could not extract company slug from URL", 0)
            return {
                'company_name': 'N/A',
                'location': 'N/A',
                'description': 'N/A',
                'funding_details': 'N/A',
                'investors': 'N/A',
                'error': 'Invalid URL format'
            }

        try:
            # Get basic organization data
            org_data = self.get_organization_data(company_slug)
            if not org_data:
                self.update_progress("error", "Could not fetch organization data", 0)
                return {
                    'company_name': 'N/A',
                    'location': 'N/A',
                    'description': 'N/A',
                    'funding_details': 'N/A',
                    'investors': 'N/A',
                    'error': 'Organization not found'
                }

            # Get additional data
            funding_rounds = self.get_funding_rounds(company_slug)
            investors = self.get_investors(company_slug)
            team_members = self.get_team_members(company_slug)
            news_items = self.get_news(company_slug)

            # Format data
            data = {
                'company_name': org_data.get('name', 'N/A'),
                'location': self.format_location(org_data),
                'description': org_data.get('description', org_data.get('short_description', 'N/A')),
                'funding_details': self.format_funding_details(funding_rounds),
                'investors': self.format_investors(investors),
                'founded_date': org_data.get('founded_on', 'N/A'),
                'employee_count': org_data.get('num_employees_enum', 'N/A'),
                'website': org_data.get('homepage_url', 'N/A'),
                'industry': self.format_categories(org_data),
                'headquarters': self.format_headquarters(org_data),
                'contact_info': org_data.get('contact_email', 'N/A'),
                'social_media': self.format_social_media(org_data),
                'key_people': self.format_team_members(team_members),
                'recent_news': self.format_news(news_items)
            }

            # Save data
            self.update_progress("save", "Saving extracted data", 99)
            with open('company_data.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)

            self.update_progress("complete", "API scraping completed successfully", 100)

            logger.info("API scraping completed successfully")
            return data

        except Exception as e:
            logger.error(f"Error during API scraping: {e}")
            self.update_progress("error", f"API scraping failed: {str(e)}", 0)
            return {
                'company_name': 'N/A',
                'location': 'N/A',
                'description': 'N/A',
                'funding_details': 'N/A',
                'investors': 'N/A',
                'error': f'API scraping failed: {str(e)}'
            }

    def format_location(self, org_data):
        """Format location data"""
        locations = org_data.get('location_identifiers', [])
        if locations:
            location_names = [loc.get('value', '') for loc in locations if loc.get('value')]
            return ', '.join(location_names[:3])  # Limit to 3 locations
        return 'N/A'

    def format_categories(self, org_data):
        """Format categories/industries"""
        categories = org_data.get('categories', [])
        if categories:
            category_names = [cat.get('value', '') for cat in categories if cat.get('value')]
            return ', '.join(category_names[:5])  # Limit to 5 categories
        return 'N/A'

    def format_headquarters(self, org_data):
        """Format headquarters location"""
        hq = org_data.get('headquarters', {})
        if hq:
            city = hq.get('city', '')
            region = hq.get('region', '')
            country = hq.get('country', '')
            hq_parts = [part for part in [city, region, country] if part]
            return ', '.join(hq_parts)
        return 'N/A'

    def format_social_media(self, org_data):
        """Format social media links"""
        social = []
        if org_data.get('linkedin'):
            social.append(f"LinkedIn: {org_data['linkedin']}")
        if org_data.get('twitter'):
            social.append(f"Twitter: {org_data['twitter']}")
        if org_data.get('facebook'):
            social.append(f"Facebook: {org_data['facebook']}")
        return '; '.join(social) if social else 'N/A'

def scrape_crunchbase_company_api(url, progress_callback=None):
    """Wrapper function for API scraping"""
    scraper = CrunchbaseAPIScraper(progress_callback)
    return scraper.scrape_company_api(url)

if __name__ == "__main__":
    # Example usage
    urls = [
        "https://crunchbase.com/organization/uber",
    ]

    for url in urls:
        try:
            print(f"API Scraping {url}...")
            result = scrape_crunchbase_company_api(url)
            print(f"Result: {result}")
            time.sleep(2)  # Rate limiting between requests
        except ValueError as e:
            print(f"Configuration Error: {e}")
            print("Please configure your Crunchbase API key in config.json")
        except Exception as e:
            print(f"Unexpected error: {e}")
