import json
import time
import logging
import random
import requests
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from fake_useragent import UserAgent
from urllib.parse import urlparse, urljoin, quote
from bs4 import BeautifulSoup
import re
import hashlib
import os
from datetime import datetime, timedelta

# Import company search engine
from company_search import search_company_sources

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    config = {
        "scraper": {
            "max_retries": 3,
            "retry_delay": 5,
            "page_load_timeout": 60,
            "human_like_delays": {"min": 1, "max": 3},
            "headless": False,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "cache_enabled": True,
            "cache_duration_hours": 24,
            "max_sources_per_company": 5
        }
    }

# Set up logging
logging.basicConfig(
    level=getattr(logging, config.get('logging', {}).get('level', 'INFO')),
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=config.get('logging', {}).get('file', 'scraper.log')
)
logger = logging.getLogger(__name__)

# Create cache directory
CACHE_DIR = 'cache'
os.makedirs(CACHE_DIR, exist_ok=True)

class MultiSourceCompanyScraper:
    def __init__(self, progress_callback=None):
        self.ua = UserAgent()
        self.driver = None
        self.progress_callback = progress_callback
        self.scraper_config = config.get('scraper', {})

    def update_progress(self, step, message, percentage=None):
        if self.progress_callback:
            self.progress_callback(step, message, percentage)
        logger.info(f"Progress: {step} - {message}")

    def create_stealth_driver(self):
        """Create a stealthy Chrome driver"""
        self.update_progress("driver", "Creating stealth browser driver", 5)

        options = uc.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-field-trial-config")
        options.add_argument("--disable-back-forward-cache")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-images")
        options.add_argument("--disable-web-security")
        options.add_argument("--allow-running-insecure-content")

        user_agent = self.scraper_config.get('user_agent', "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        options.add_argument(f"--user-agent={user_agent}")
        options.add_argument("--window-size=1920,1080")

        options.add_argument("--disable-blink-features=AutomationControlled")

        driver = uc.Chrome(options=options, headless=self.scraper_config.get('headless', False))

        stealth_js = """
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
        Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
        Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_JSON;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Object;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Proxy;
        """

        driver.execute_script(stealth_js)
        driver.set_window_size(1920, 1080)

        self.update_progress("driver_ready", "Browser driver initialized", 10)
        return driver

    def human_like_delay(self, min_delay=1, max_delay=3):
        time.sleep(random.uniform(min_delay, max_delay))

    def scrape_linkedin_company(self, company_name):
        """Scrape company data from LinkedIn with updated selectors"""
        self.update_progress("linkedin", f"Scraping LinkedIn for {company_name}", 15)

        try:
            linkedin_url = f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-').replace('&', 'and')}"
            self.driver.get(linkedin_url)
            self.human_like_delay(3, 5)

            # Wait for page load
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )

            data = {}

            # Company name - multiple fallback selectors
            try:
                name_selectors = [
                    'h1[data-test-id="main-heading"]',
                    'h1.org-top-card-layout__title',
                    '.org-top-card-summary__title',
                    'h1',
                    '.pv-text-details__left-panel h1',
                    '[data-test-id="organization-name"]'
                ]
                for selector in name_selectors:
                    try:
                        name_elem = WebDriverWait(self.driver, 5).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                        name_text = name_elem.text.strip()
                        if name_text and len(name_text) > 2:
                            data['company_name_linkedin'] = name_text
                            break
                    except:
                        continue
            except:
                pass

            # Description - enhanced selectors
            try:
                desc_selectors = [
                    '[data-test-id="about-us__description"]',
                    '.org-about-us-organization-description__text',
                    '.pv-about__summary-text',
                    '.org-about-section-module__description',
                    'p[data-test-id="about-us__description"]',
                    '.about-us-description'
                ]
                for selector in desc_selectors:
                    try:
                        desc_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        desc_text = desc_elem.text.strip()
                        if desc_text and len(desc_text) > 20:
                            data['description_linkedin'] = desc_text
                            break
                    except:
                        continue
            except:
                pass

            # Industry - improved detection
            try:
                industry_selectors = [
                    '.org-top-card-summary-info-list__info-item',
                    '.industry',
                    '[data-test-id="industry"]',
                    '.org-page-details-module__card-spacing dd'
                ]
                for selector in industry_selectors:
                    try:
                        industry_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in industry_elems:
                            text = elem.text.strip()
                            # Look for industry-related content
                            if any(keyword in text.lower() for keyword in ['industry', 'sector', 'technology', 'software', 'finance', 'healthcare', 'retail']):
                                if 'industry' in text.lower():
                                    data['industry_linkedin'] = text.replace('Industry', '').replace(':', '').strip()
                                else:
                                    data['industry_linkedin'] = text
                                break
                        if 'industry_linkedin' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Website - multiple fallback methods
            try:
                website_selectors = [
                    'a[data-test-id="org-top-card-summary__website"]',
                    '.org-about-us-company-module__website a',
                    '.pv-contact-info__contact-link[href*="http"]',
                    'a[href*="."][href*="com"]',
                    'a[href*="."][href*="org"]',
                    'a[href*="."][href*="net"]'
                ]
                for selector in website_selectors:
                    try:
                        website_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in website_elems:
                            href = elem.get_attribute('href')
                            if href and 'linkedin.com' not in href and 'http' in href:
                                # Validate URL format
                                if href.startswith('http') and '.' in href:
                                    data['website_linkedin'] = href
                                    break
                        if 'website_linkedin' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Headquarters/Location - enhanced detection
            try:
                location_selectors = [
                    '.org-top-card-summary-info-list__info-item',
                    '.org-location-card__address',
                    '[data-test-id="headquarters"]',
                    '.org-page-details-module__card-spacing dd'
                ]
                for selector in location_selectors:
                    try:
                        location_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in location_elems:
                            text = elem.text.strip()
                            # Look for location patterns
                            if any(pattern in text.lower() for pattern in [
                                'san francisco', 'new york', 'london', 'berlin', 'paris', 'tokyo',
                                'singapore', 'los angeles', 'chicago', 'houston', 'seattle', 'austin',
                                'boston', 'miami', 'california', 'texas', 'florida', 'washington'
                            ]) or (',' in text and len(text.split(',')) >= 2):
                                data['headquarters_linkedin'] = text
                                data['location_linkedin'] = text
                                break
                        if 'headquarters_linkedin' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Employee count - improved detection
            try:
                employee_selectors = [
                    '.org-top-card-summary-info-list__info-item',
                    '.org-about-company-module__company-size',
                    '[data-test-id="company-size"]',
                    '.org-page-details-module__card-spacing dd'
                ]
                for selector in employee_selectors:
                    try:
                        employee_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in employee_elems:
                            text = elem.text.strip()
                            # Look for employee count patterns
                            if any(keyword in text.lower() for keyword in ['employees', 'employee', 'people', 'team members']):
                                data['employee_count_linkedin'] = text
                                break
                            # Also check for number ranges like "1,001-5,000 employees"
                            elif any(char.isdigit() for char in text) and ('-' in text or 'to' in text.lower()):
                                data['employee_count_linkedin'] = text
                                break
                        if 'employee_count_linkedin' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Founded date - new field
            try:
                founded_selectors = [
                    '.org-page-details-module__card-spacing dd',
                    '[data-test-id="founded"]',
                    '.org-about-company-module__founded'
                ]
                for selector in founded_selectors:
                    try:
                        founded_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in founded_elems:
                            text = elem.text.strip()
                            # Look for year patterns
                            if re.search(r'\b(19|20)\d{2}\b', text):
                                data['founded_date_linkedin'] = text
                                break
                        if 'founded_date_linkedin' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Social media links - new field
            try:
                social_selectors = [
                    '.org-about-us-company-module__social a',
                    '.pv-contact-info__contact-link[href*="twitter"]',
                    '.pv-contact-info__contact-link[href*="linkedin"]',
                    '.pv-contact-info__contact-link[href*="facebook"]',
                    'a[href*="twitter.com"]',
                    'a[href*="facebook.com"]',
                    'a[href*="instagram.com"]'
                ]
                social_links = []
                for selector in social_selectors:
                    try:
                        social_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in social_elems:
                            href = elem.get_attribute('href')
                            if href and any(platform in href for platform in ['twitter.com', 'facebook.com', 'instagram.com', 'linkedin.com']):
                                social_links.append(href)
                    except:
                        continue

                if social_links:
                    data['social_media_linkedin'] = ', '.join(social_links[:3])  # Limit to 3 links
            except:
                pass

            logger.info(f"LinkedIn data extracted: {list(data.keys())}")
            return data

        except Exception as e:
            logger.warning(f"Error scraping LinkedIn for {company_name}: {e}")
            return {}

    def scrape_wikipedia_company(self, company_name):
        """Scrape company data from Wikipedia"""
        self.update_progress("wikipedia", f"Scraping Wikipedia for {company_name}", 30)

        try:
            # Try different Wikipedia URL formats
            wiki_urls = [
                f"https://en.wikipedia.org/wiki/{company_name.replace(' ', '_')}",
                f"https://en.wikipedia.org/wiki/{company_name.replace(' ', '_')}_(company)"
            ]

            for wiki_url in wiki_urls:
                try:
                    self.driver.get(wiki_url)
                    self.human_like_delay(2, 4)

                    # Check if page exists
                    if "Wikipedia does not have an article" in self.driver.page_source:
                        continue

                    WebDriverWait(self.driver, 20).until(
                        EC.presence_of_element_located((By.ID, 'firstHeading'))
                    )

                    data = {}

                    # Company name
                    try:
                        title_elem = self.driver.find_element(By.ID, 'firstHeading')
                        data['company_name_wikipedia'] = title_elem.text.strip()
                    except:
                        pass

                    # Get infobox data
                    try:
                        infobox = self.driver.find_element(By.CLASS_NAME, 'infobox')
                        rows = infobox.find_elements(By.TAG_NAME, 'tr')

                        for row in rows:
                            try:
                                th = row.find_element(By.TAG_NAME, 'th')
                                td = row.find_element(By.TAG_NAME, 'td')
                                label = th.text.strip().lower()
                                value = td.text.strip()

                                if 'industry' in label:
                                    data['industry_wikipedia'] = value
                                elif 'founded' in label or 'founding' in label:
                                    data['founded_date_wikipedia'] = value
                                elif 'headquarters' in label:
                                    data['headquarters_wikipedia'] = value
                                elif 'website' in label:
                                    links = td.find_elements(By.TAG_NAME, 'a')
                                    for link in links:
                                        href = link.get_attribute('href')
                                        if href and 'wikipedia' not in href:
                                            data['website_wikipedia'] = href
                                            break
                                elif 'employees' in label:
                                    data['employee_count_wikipedia'] = value
                            except:
                                continue
                    except:
                        pass

                    # Get first paragraph as description
                    try:
                        first_para = self.driver.find_element(By.CSS_SELECTOR, '#mw-content-text p:not(.mw-empty-elt)')
                        data['description_wikipedia'] = first_para.text.strip()[:500]
                    except:
                        pass

                    if data:
                        logger.info(f"Wikipedia data extracted: {list(data.keys())}")
                        return data

                except:
                    continue

            return {}

        except Exception as e:
            logger.warning(f"Error scraping Wikipedia for {company_name}: {e}")
            return {}

    def scrape_company_website(self, website_url):
        """Scrape company data from official website with enhanced extraction"""
        self.update_progress("website", f"Scraping company website: {website_url}", 45)

        try:
            self.driver.get(website_url)
            self.human_like_delay(3, 5)

            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )

            data = {}

            # Company name from title - improved parsing
            try:
                title = self.driver.title
                if title and len(title) > 3:
                    # Remove common suffixes and clean up
                    clean_title = title.split('|')[0].split('-')[0].split('–')[0].strip()
                    # Remove common website suffixes
                    clean_title = re.sub(r'\s*(Home|Welcome|Official Site|Official Website)\s*$', '', clean_title, flags=re.IGNORECASE)
                    if len(clean_title) > 2:
                        data['company_name_website'] = clean_title
            except:
                pass

            # Description from meta description - multiple fallbacks
            try:
                meta_selectors = ['meta[name="description"]', 'meta[property="og:description"]', 'meta[name="twitter:description"]']
                for selector in meta_selectors:
                    try:
                        meta_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        content = meta_elem.get_attribute('content')
                        if content and len(content) > 20:
                            data['description_website'] = content
                            break
                    except:
                        continue
            except:
                pass

            # Look for "About Us" section - enhanced navigation
            try:
                about_selectors = [
                    'a[href*="about"]', 'a[href*="About"]', 'a[href*="about-us"]', 'a[href*="aboutus"]',
                    '.about-us', '#about', '.about', '[data-section="about"]',
                    'nav a:contains("About")', '.menu a:contains("About")'
                ]

                for selector in about_selectors:
                    try:
                        about_links = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for link in about_links:
                            if link.is_displayed() and link.text.strip():
                                try:
                                    link.click()
                                    self.human_like_delay(2, 3)

                                    # Extract text from about page
                                    paragraphs = self.driver.find_elements(By.TAG_NAME, 'p')
                                    about_text = ""
                                    for p in paragraphs[:8]:  # More paragraphs for better content
                                        text = p.text.strip()
                                        if len(text) > 30 and not text.startswith('©'):  # Avoid copyright notices
                                            about_text += text + " "
                                            if len(about_text) > 500:  # Sufficient content
                                                break

                                    if about_text and len(about_text) > 100:
                                        data['description_website'] = about_text.strip()[:1200]
                                    break
                                except:
                                    continue
                        if 'description_website' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Contact information - enhanced email and phone detection
            try:
                contact_selectors = [
                    'a[href*="contact"]', 'a[href*="Contact"]', 'a[href*="contact-us"]',
                    '.contact', '#contact', '.contact-us', '[data-section="contact"]'
                ]

                for selector in contact_selectors:
                    try:
                        contact_links = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for link in contact_links:
                            if link.is_displayed():
                                try:
                                    link.click()
                                    self.human_like_delay(2, 3)

                                    # Look for email and phone
                                    page_source = self.driver.page_source

                                    # Email pattern
                                    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                                    emails = re.findall(email_pattern, page_source)
                                    if emails:
                                        data['contact_info_website'] = emails[0]

                                    # Phone pattern (basic)
                                    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
                                    phones = re.findall(phone_pattern, page_source)
                                    if phones and 'contact_info_website' not in data:
                                        data['contact_info_website'] = f"Phone: {phones[0]}"

                                    break
                                except:
                                    continue
                        if 'contact_info_website' in data:
                            break
                    except:
                        continue
            except:
                pass

            # Social media links - new field
            try:
                social_selectors = [
                    'a[href*="twitter.com"]', 'a[href*="facebook.com"]', 'a[href*="linkedin.com"]',
                    'a[href*="instagram.com"]', 'a[href*="youtube.com"]', 'a[href*="github.com"]',
                    '.social a', '.social-media a', '.footer a[href*="social"]'
                ]
                social_links = []
                for selector in social_selectors:
                    try:
                        social_elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        for elem in social_elems:
                            href = elem.get_attribute('href')
                            if href and any(platform in href for platform in [
                                'twitter.com', 'facebook.com', 'linkedin.com', 'instagram.com',
                                'youtube.com', 'github.com', 'tiktok.com'
                            ]):
                                social_links.append(href)
                    except:
                        continue

                if social_links:
                    data['social_media_website'] = ', '.join(list(set(social_links))[:4])  # Remove duplicates, limit to 4
            except:
                pass

            # Try to get homepage description if about page didn't work
            if 'description_website' not in data:
                try:
                    # Look for main content areas
                    content_selectors = ['main p', '.content p', '.hero p', '.intro p', '#content p']
                    for selector in content_selectors:
                        try:
                            content_paras = self.driver.find_elements(By.CSS_SELECTOR, selector)
                            content_text = ""
                            for p in content_paras[:3]:
                                text = p.text.strip()
                                if len(text) > 50:
                                    content_text += text + " "
                                    if len(content_text) > 300:
                                        break

                            if content_text and len(content_text) > 100:
                                data['description_website'] = content_text.strip()[:800]
                            break
                        except:
                            continue
                except:
                    pass

            logger.info(f"Website data extracted: {list(data.keys())}")
            return data

        except Exception as e:
            logger.warning(f"Error scraping website {website_url}: {e}")
            return {}

    def aggregate_data(self, linkedin_data, wikipedia_data, website_data):
        """Aggregate data from multiple sources with enhanced merging"""
        self.update_progress("aggregating", "Aggregating data from all sources", 80)

        aggregated = {
            'company_name': 'N/A',
            'location': 'N/A',
            'description': 'N/A',
            'funding_details': 'N/A',
            'investors': 'N/A',
            'founded_date': 'N/A',
            'employee_count': 'N/A',
            'website': 'N/A',
            'industry': 'N/A',
            'headquarters': 'N/A',
            'contact_info': 'N/A',
            'social_media': 'N/A',
            'recent_news': 'N/A',
            'key_people': 'N/A',
            'data_sources': []
        }

        # Company name - prefer official sources with better validation
        name_sources = [
            website_data.get('company_name_website'),
            wikipedia_data.get('company_name_wikipedia'),
            linkedin_data.get('company_name_linkedin')
        ]

        for name in name_sources:
            if name and name != 'N/A' and len(name.strip()) > 2 and not name.isdigit():
                aggregated['company_name'] = name.strip()
                break

        # Description - combine from multiple sources with better deduplication
        descriptions = []
        desc_sources = [
            ('Website', website_data.get('description_website')),
            ('Wikipedia', wikipedia_data.get('description_wikipedia')),
            ('LinkedIn', linkedin_data.get('description_linkedin'))
        ]

        for source_name, desc in desc_sources:
            if desc and desc != 'N/A' and len(desc.strip()) > 20:
                # Truncate and add source
                truncated_desc = desc.strip()[:400] + "..." if len(desc) > 400 else desc.strip()
                descriptions.append(f"{source_name}: {truncated_desc}")

        if descriptions:
            aggregated['description'] = ' | '.join(descriptions)

        # Website - enhanced validation
        website_sources = [
            linkedin_data.get('website_linkedin'),
            wikipedia_data.get('website_wikipedia'),
            website_data.get('website_linkedin')  # fallback
        ]

        for website in website_sources:
            if website and website != 'N/A' and website.startswith('http') and '.' in website:
                # Clean up URL
                clean_url = website.rstrip('/')
                if not clean_url.endswith(('wikipedia.org', 'linkedin.com')):
                    aggregated['website'] = clean_url
                    break

        # Industry - improved merging
        industry_sources = [
            linkedin_data.get('industry_linkedin'),
            wikipedia_data.get('industry_wikipedia')
        ]

        for industry in industry_sources:
            if industry and industry != 'N/A' and len(industry.strip()) > 2:
                # Clean up industry text
                clean_industry = industry.strip()
                if clean_industry.lower().startswith('industry'):
                    clean_industry = clean_industry[8:].strip()
                if clean_industry.startswith(':'):
                    clean_industry = clean_industry[1:].strip()
                aggregated['industry'] = clean_industry
                break

        # Headquarters/Location - enhanced detection
        location_sources = [
            linkedin_data.get('headquarters_linkedin'),
            linkedin_data.get('location_linkedin'),
            wikipedia_data.get('headquarters_wikipedia')
        ]

        for location in location_sources:
            if location and location != 'N/A' and len(location.strip()) > 2:
                # Validate location format
                loc_text = location.strip()
                if (',' in loc_text and len(loc_text.split(',')) >= 2) or any(city in loc_text.lower() for city in [
                    'san francisco', 'new york', 'london', 'berlin', 'paris', 'tokyo', 'singapore',
                    'los angeles', 'chicago', 'houston', 'seattle', 'austin', 'boston', 'miami'
                ]):
                    aggregated['headquarters'] = loc_text
                    aggregated['location'] = loc_text
                    break

        # Founded date - multiple sources
        founded_sources = [
            linkedin_data.get('founded_date_linkedin'),
            wikipedia_data.get('founded_date_wikipedia')
        ]

        for founded in founded_sources:
            if founded and founded != 'N/A':
                # Validate date format
                if re.search(r'\b(19|20)\d{2}\b', founded):
                    aggregated['founded_date'] = founded
                    break

        # Employee count - improved validation
        employee_sources = [
            linkedin_data.get('employee_count_linkedin'),
            wikipedia_data.get('employee_count_wikipedia')
        ]

        for employees in employee_sources:
            if employees and employees != 'N/A':
                emp_text = employees.strip()
                # Check if it contains numbers or employee-related terms
                if (any(char.isdigit() for char in emp_text) or
                    any(term in emp_text.lower() for term in ['employees', 'employee', 'people', 'team'])):
                    aggregated['employee_count'] = emp_text
                    break

        # Contact info - multiple sources
        contact_sources = [
            website_data.get('contact_info_website'),
            linkedin_data.get('contact_info_linkedin')
        ]

        for contact in contact_sources:
            if contact and contact != 'N/A':
                aggregated['contact_info'] = contact
                break

        # Social media - combine from multiple sources
        social_sources = [
            linkedin_data.get('social_media_linkedin'),
            website_data.get('social_media_website')
        ]

        social_links = []
        for social in social_sources:
            if social and social != 'N/A':
                # Split and clean social links
                links = [link.strip() for link in social.split(',') if link.strip()]
                social_links.extend(links)

        if social_links:
            # Remove duplicates and limit
            unique_social = list(set(social_links))[:5]
            aggregated['social_media'] = ', '.join(unique_social)

        # Key people - new field from Wikipedia
        if wikipedia_data.get('key_people_wikipedia'):
            aggregated['key_people'] = wikipedia_data['key_people_wikipedia']

        # Funding details - new field from Wikipedia
        if wikipedia_data.get('funding_details_wikipedia'):
            aggregated['funding_details'] = wikipedia_data['funding_details_wikipedia']

        # Track data sources with counts
        sources_used = []
        if linkedin_data:
            sources_used.append('LinkedIn')
        if wikipedia_data:
            sources_used.append('Wikipedia')
        if website_data:
            sources_used.append('Company Website')

        aggregated['data_sources'] = sources_used

        # Add data quality score (simple heuristic)
        data_quality = sum(1 for value in aggregated.values()
                          if value != 'N/A' and value != [] and value is not None)
        aggregated['data_quality_score'] = f"{data_quality}/{len(aggregated)-2}"  # -2 for data_sources and quality_score

        return aggregated

    def scrape_company_multisource(self, company_name, website_url=None, retries=2):
        """Main multi-source scraping function"""
        for attempt in range(retries + 1):
            try:
                self.update_progress("start", f"Starting multi-source scrape for {company_name} (attempt {attempt + 1})", 0)

                # Create driver
                self.driver = self.create_stealth_driver()

                all_data = {}

                # 1. Scrape LinkedIn
                linkedin_data = self.scrape_linkedin_company(company_name)
                all_data.update(linkedin_data)

                # 2. Scrape Wikipedia
                wikipedia_data = self.scrape_wikipedia_company(company_name)
                all_data.update(wikipedia_data)

                # 3. Scrape company website if URL provided
                website_data = {}
                if website_url:
                    website_data = self.scrape_company_website(website_url)
                    all_data.update(website_data)

                # 4. Aggregate data
                final_data = self.aggregate_data(linkedin_data, wikipedia_data, website_data)

                # Save raw data
                self.update_progress("save", "Saving extracted data", 95)
                with open('company_data_multisource.json', 'w', encoding='utf-8') as f:
                    json.dump(all_data, f, indent=4, ensure_ascii=False)

                with open('company_data_aggregated.json', 'w', encoding='utf-8') as f:
                    json.dump(final_data, f, indent=4, ensure_ascii=False)

                self.update_progress("complete", "Multi-source scraping completed", 100)

                logger.info(f"Multi-source scraping completed for {company_name}")
                return final_data

            except Exception as e:
                logger.error(f"Error during multi-source scraping attempt {attempt + 1}: {e}")
                self.update_progress("error", f"Error on attempt {attempt + 1}: {str(e)}", 0)

                if attempt < retries:
                    wait_time = 10
                    self.update_progress("retry", f"Retrying in {wait_time} seconds", 0)
                    time.sleep(wait_time)
                else:
                    self.update_progress("failed", "All retry attempts exhausted", 0)

            finally:
                if self.driver:
                    try:
                        self.driver.quit()
                    except:
                        pass

        return {
            'company_name': 'N/A',
            'error': 'Failed to scrape from any source'
        }

    def get_cache_key(self, company_name):
        """Generate cache key for company data"""
        return hashlib.md5(company_name.lower().strip().encode()).hexdigest()

    def get_cached_data(self, company_name):
        """Check if company data is cached and still valid"""
        if not self.scraper_config.get('cache_enabled', True):
            return None

        cache_key = self.get_cache_key(company_name)
        cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")

        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)

                # Check if cache is still valid
                cache_time = cached_data.get('cache_timestamp', 0)
                cache_duration = self.scraper_config.get('cache_duration_hours', 24) * 3600
                current_time = time.time()

                if current_time - cache_time < cache_duration:
                    logger.info(f"Using cached data for {company_name}")
                    return cached_data.get('data')

                # Cache expired
                os.remove(cache_file)

            except Exception as e:
                logger.warning(f"Error reading cache for {company_name}: {e}")

        return None

    def save_to_cache(self, company_name, data):
        """Save company data to cache"""
        if not self.scraper_config.get('cache_enabled', True):
            return

        cache_key = self.get_cache_key(company_name)
        cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")

        try:
            cache_data = {
                'company_name': company_name,
                'cache_timestamp': time.time(),
                'data': data
            }

            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Cached data for {company_name}")

        except Exception as e:
            logger.warning(f"Error saving cache for {company_name}: {e}")

    def scrape_company_universal(self, company_name, max_sources=None):
        """Universal scraping function that can fetch data for any company"""
        self.update_progress("universal_start", f"Starting universal scrape for {company_name}", 0)

        # Check cache first
        cached_data = self.get_cached_data(company_name)
        if cached_data:
            self.update_progress("cache_hit", f"Using cached data for {company_name}", 100)
            return cached_data

        # Find company data sources
        self.update_progress("search_sources", f"Finding data sources for {company_name}", 5)
        data_sources = search_company_sources(company_name, self.update_progress)

        if not data_sources:
            self.update_progress("no_sources", f"No data sources found for {company_name}", 0)
            return {
                'company_name': company_name,
                'error': 'No data sources found',
                'data_sources': []
            }

        # Limit sources if specified
        if max_sources:
            # Prioritize sources
            priority_sources = ['company_website', 'linkedin', 'wikipedia', 'crunchbase', 'angellist']
            limited_sources = {}

            for source in priority_sources:
                if source in data_sources and len(limited_sources) < max_sources:
                    limited_sources[source] = data_sources[source]

            # Add additional sources if we haven't reached the limit
            for source, url in data_sources.get('additional_sources', {}).items():
                if len(limited_sources) < max_sources:
                    limited_sources[source] = url

            data_sources = limited_sources

        self.update_progress("sources_found", f"Found {len(data_sources)} data sources", 10)

        # Create driver for scraping
        self.driver = self.create_stealth_driver()

        all_data = {}
        scraped_sources = []

        try:
            # Scrape each source
            source_progress = 10
            progress_increment = 70 / len(data_sources) if data_sources else 0

            for source_name, source_url in data_sources.items():
                if source_name == 'additional_sources':
                    continue

                try:
                    self.update_progress(f"scraping_{source_name}", f"Scraping {source_name}", source_progress)

                    if source_name == 'linkedin':
                        source_data = self.scrape_linkedin_company(company_name)
                    elif source_name == 'wikipedia':
                        source_data = self.scrape_wikipedia_company(company_name)
                    elif source_name == 'company_website':
                        source_data = self.scrape_company_website(source_url)
                    else:
                        # For other sources, try basic scraping
                        source_data = self.scrape_generic_source(source_url, source_name)

                    if source_data:
                        all_data.update(source_data)
                        scraped_sources.append(source_name)
                        logger.info(f"Successfully scraped {source_name}")

                    source_progress += progress_increment

                except Exception as e:
                    logger.warning(f"Failed to scrape {source_name}: {e}")
                    continue

            # Aggregate data
            self.update_progress("aggregating", "Aggregating data from all sources", 80)
            final_data = self.aggregate_data_universal(all_data, scraped_sources)

            # Add metadata
            final_data['scraped_at'] = datetime.now().isoformat()
            final_data['data_sources'] = scraped_sources
            final_data['total_sources_found'] = len(data_sources)

            # Save to cache
            self.save_to_cache(company_name, final_data)

            # Save raw data
            self.update_progress("save", "Saving extracted data", 95)
            with open('company_data_multisource.json', 'w', encoding='utf-8') as f:
                json.dump(all_data, f, indent=4, ensure_ascii=False)

            with open('company_data_aggregated.json', 'w', encoding='utf-8') as f:
                json.dump(final_data, f, indent=4, ensure_ascii=False)

            self.update_progress("complete", "Universal scraping completed", 100)

            logger.info(f"Universal scraping completed for {company_name}")
            return final_data

        except Exception as e:
            logger.error(f"Error during universal scraping: {e}")
            self.update_progress("error", f"Universal scraping failed: {str(e)}", 0)

            return {
                'company_name': company_name,
                'error': f'Universal scraping failed: {str(e)}',
                'data_sources': scraped_sources
            }

        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass

    def scrape_generic_source(self, url, source_name):
        """Scrape data from generic sources like AngelList, Product Hunt, etc."""
        try:
            self.driver.get(url)
            self.human_like_delay(2, 4)

            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )

            data = {}

            # Try to extract basic information based on source type
            if 'angellist' in source_name:
                data = self.scrape_angellist(url)
            elif 'producthunt' in source_name:
                data = self.scrape_producthunt(url)
            elif 'glassdoor' in source_name:
                data = self.scrape_glassdoor(url)
            elif 'crunchbase' in source_name:
                data = self.scrape_crunchbase_basic(url)
            else:
                # Generic extraction
                data = self.scrape_generic_website(url, source_name)

            return data

        except Exception as e:
            logger.warning(f"Error scraping generic source {source_name}: {e}")
            return {}

    def scrape_angellist(self, url):
        """Scrape basic data from AngelList"""
        data = {}
        try:
            # Company name
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, 'h1, .company-name, .startup-name')
                data['company_name_angellist'] = name_elem.text.strip()
            except:
                pass

            # Description
            try:
                desc_elem = self.driver.find_element(By.CSS_SELECTOR, '.description, .company-description, .startup-description')
                data['description_angellist'] = desc_elem.text.strip()[:500]
            except:
                pass

            # Location
            try:
                loc_elem = self.driver.find_element(By.CSS_SELECTOR, '.location, .company-location')
                data['location_angellist'] = loc_elem.text.strip()
            except:
                pass

        except Exception as e:
            logger.warning(f"Error scraping AngelList: {e}")

        return data

    def scrape_producthunt(self, url):
        """Scrape basic data from Product Hunt"""
        data = {}
        try:
            # Product name
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, 'h1, .product-name, .title')
                data['company_name_producthunt'] = name_elem.text.strip()
            except:
                pass

            # Description
            try:
                desc_elem = self.driver.find_element(By.CSS_SELECTOR, '.description, .product-description, .tagline')
                data['description_producthunt'] = desc_elem.text.strip()[:500]
            except:
                pass

        except Exception as e:
            logger.warning(f"Error scraping Product Hunt: {e}")

        return data

    def scrape_glassdoor(self, url):
        """Scrape basic data from Glassdoor"""
        data = {}
        try:
            # Company name
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, 'h1, .company-name')
                data['company_name_glassdoor'] = name_elem.text.strip()
            except:
                pass

            # Rating
            try:
                rating_elem = self.driver.find_element(By.CSS_SELECTOR, '.rating, .company-rating')
                data['rating_glassdoor'] = rating_elem.text.strip()
            except:
                pass

            # Employee count
            try:
                emp_elem = self.driver.find_element(By.CSS_SELECTOR, '.employees, .company-size')
                data['employee_count_glassdoor'] = emp_elem.text.strip()
            except:
                pass

        except Exception as e:
            logger.warning(f"Error scraping Glassdoor: {e}")

        return data

    def scrape_crunchbase_basic(self, url):
        """Scrape basic data from Crunchbase (without API)"""
        data = {}
        try:
            # This would be very limited due to CAPTCHAs, but let's try basic extraction
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, 'h1, .company-name')
                data['company_name_crunchbase'] = name_elem.text.strip()
            except:
                pass

        except Exception as e:
            logger.warning(f"Error scraping Crunchbase: {e}")

        return data

    def scrape_generic_website(self, url, source_name):
        """Generic website scraping for additional sources"""
        data = {}
        try:
            # Company name from title
            try:
                title = self.driver.title
                if title and len(title) > 3:
                    clean_title = title.split('|')[0].split('-')[0].strip()
                    data[f'company_name_{source_name}'] = clean_title
            except:
                pass

            # Description from meta
            try:
                meta_elem = self.driver.find_element(By.CSS_SELECTOR, 'meta[name="description"]')
                content = meta_elem.get_attribute('content')
                if content and len(content) > 20:
                    data[f'description_{source_name}'] = content
            except:
                pass

        except Exception as e:
            logger.warning(f"Error scraping generic website {source_name}: {e}")

        return data

    def aggregate_data_universal(self, all_data, sources_used):
        """Enhanced aggregation for universal scraping"""
        self.update_progress("aggregating", "Aggregating data from all sources", 80)

        aggregated = {
            'company_name': 'N/A',
            'location': 'N/A',
            'description': 'N/A',
            'funding_details': 'N/A',
            'investors': 'N/A',
            'founded_date': 'N/A',
            'employee_count': 'N/A',
            'website': 'N/A',
            'industry': 'N/A',
            'headquarters': 'N/A',
            'contact_info': 'N/A',
            'social_media': 'N/A',
            'recent_news': 'N/A',
            'key_people': 'N/A',
            'technologies': 'N/A',
            'competitors': 'N/A',
            'data_sources': sources_used,
            'data_quality_score': '0/0'
        }

        # Company name - collect from all sources
        name_candidates = []
        for key, value in all_data.items():
            if 'company_name' in key and value and value != 'N/A' and len(value.strip()) > 2:
                name_candidates.append((value.strip(), key))

        if name_candidates:
            # Prefer official website, then Wikipedia, then others
            name_priority = ['website', 'wikipedia', 'linkedin', 'angellist', 'producthunt']
            for priority in name_priority:
                for name, source in name_candidates:
                    if priority in source.lower():
                        aggregated['company_name'] = name
                        break
                if aggregated['company_name'] != 'N/A':
                    break

            # Fallback to first available
            if aggregated['company_name'] == 'N/A':
                aggregated['company_name'] = name_candidates[0][0]

        # Description - combine from multiple sources
        descriptions = []
        for key, value in all_data.items():
            if 'description' in key and value and value != 'N/A' and len(value.strip()) > 20:
                source_name = key.replace('description_', '').replace('_', ' ').title()
                truncated_desc = value.strip()[:400] + "..." if len(value) > 400 else value.strip()
                descriptions.append(f"{source_name}: {truncated_desc}")

        if descriptions:
            aggregated['description'] = ' | '.join(descriptions[:3])  # Limit to 3 sources

        # Website - find official website
        for key, value in all_data.items():
            if 'website' in key and value and value != 'N/A' and value.startswith('http'):
                if not any(skip in value.lower() for skip in ['linkedin.com', 'wikipedia.org', 'angellist.com']):
                    aggregated['website'] = value.rstrip('/')
                    break

        # Industry
        for key, value in all_data.items():
            if 'industry' in key and value and value != 'N/A':
                aggregated['industry'] = value.strip()
                break

        # Location/Headquarters
        location_candidates = []
        for key, value in all_data.items():
            if ('location' in key or 'headquarters' in key) and value and value != 'N/A':
                location_candidates.append(value.strip())

        if location_candidates:
            aggregated['location'] = location_candidates[0]
            aggregated['headquarters'] = location_candidates[0]

        # Founded date
        for key, value in all_data.items():
            if 'founded' in key and value and value != 'N/A':
                if re.search(r'\b(19|20)\d{2}\b', value):
                    aggregated['founded_date'] = value
                    break

        # Employee count
        for key, value in all_data.items():
            if 'employee' in key and value and value != 'N/A':
                aggregated['employee_count'] = value
                break

        # Contact info
        for key, value in all_data.items():
            if 'contact' in key and value and value != 'N/A':
                aggregated['contact_info'] = value
                break

        # Social media - combine all
        social_links = []
        for key, value in all_data.items():
            if 'social' in key and value and value != 'N/A':
                links = [link.strip() for link in value.split(',') if link.strip()]
                social_links.extend(links)

        if social_links:
            unique_social = list(set(social_links))[:5]
            aggregated['social_media'] = ', '.join(unique_social)

        # Key people
        for key, value in all_data.items():
            if 'key_people' in key and value and value != 'N/A':
                aggregated['key_people'] = value
                break

        # Technologies (new field)
        for key, value in all_data.items():
            if 'technologies' in key and value and value != 'N/A':
                aggregated['technologies'] = value
                break

        # Calculate data quality score
        filled_fields = sum(1 for value in aggregated.values()
                           if value != 'N/A' and value != [] and value is not None and str(value).strip())
        total_fields = len(aggregated) - 2  # Exclude data_sources and quality_score
        aggregated['data_quality_score'] = f"{filled_fields}/{total_fields}"

        return aggregated

    def quick_test(self, company_name="test"):
        """Quick test function to verify basic functionality"""
        try:
            self.update_progress("test", f"Running quick test for {company_name}", 0)

            # Create driver
            self.driver = self.create_stealth_driver()

            # Just test Wikipedia (simplest)
            self.driver.get(f"https://en.wikipedia.org/wiki/{company_name}")
            self.human_like_delay(2, 3)

            title = self.driver.title
            self.update_progress("test_complete", f"Test successful - page title: {title}", 100)

            return {"test": "successful", "title": title}

        except Exception as e:
            self.update_progress("test_error", f"Test failed: {e}", 0)
            return {"test": "failed", "error": str(e)}

        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass

def scrape_crunchbase_company_multisource(company_name, website_url=None, progress_callback=None):
    """Wrapper function for multi-source scraping"""
    scraper = MultiSourceCompanyScraper(progress_callback)
    return scraper.scrape_company_multisource(company_name, website_url)

if __name__ == "__main__":
    # Quick test first
    print("Running quick test...")
    scraper = MultiSourceCompanyScraper()
    test_result = scraper.quick_test("Apple_Inc.")
    print(f"Test result: {test_result}")

    if test_result.get("test") == "successful":
        print("Test passed! Running full multi-source scraper...")
        result = scrape_crunchbase_company_multisource(
            "uber",
            "https://www.uber.com"
        )
        print(f"Result: {json.dumps(result, indent=2)}")
    else:
        print("Test failed, not proceeding with full scrape.")
