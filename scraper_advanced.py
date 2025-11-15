import json
import time
import logging
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.options import Options
from fake_useragent import UserAgent
import requests
from urllib.parse import urlparse, urljoin
import os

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
            "cloudflare_bypass_timeout": 300,
            "human_like_delays": {"min": 1, "max": 3},
            "scroll_steps": 3,
            "stealth_mode": True,
            "headless": False,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    }

# Set up logging
logging.basicConfig(
    level=getattr(logging, config.get('logging', {}).get('level', 'INFO')),
    format='%(asctime)s - %(levelname)s - %(message)s',
    filename=config.get('logging', {}).get('file', 'scraper.log')
)
logger = logging.getLogger(__name__)

class AdvancedCrunchbaseScraper:
    def __init__(self, progress_callback=None):
        self.ua = UserAgent()
        self.driver = None
        self.progress_callback = progress_callback
        self.scraper_config = config.get('scraper', {})
        self.session_cookies = {}
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0"
        ]

    def update_progress(self, step, message, percentage=None):
        if self.progress_callback:
            self.progress_callback(step, message, percentage)
        logger.info(f"Progress: {step} - {message}")

    def get_random_user_agent(self):
        """Get a random user agent from the pool"""
        return random.choice(self.user_agents)

    def create_ultra_stealth_driver(self):
        """Create an ultra-stealthy Chrome driver with maximum anti-detection"""
        self.update_progress("driver", "Creating ultra-stealth browser driver", 5)

        options = uc.ChromeOptions()

        # Disable all automation indicators
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.add_argument("--disable-ipc-flooding-protection")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-field-trial-config")
        options.add_argument("--disable-back-forward-cache")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--disable-component-extensions-with-background-pages")
        options.add_argument("--disable-domain-reliability")
        options.add_argument("--disable-client-side-phishing-detection")
        options.add_argument("--disable-background-networking")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--no-first-run")
        options.add_argument("--mute-audio")
        options.add_argument("--disable-sync")
        options.add_argument("--disable-translate")
        options.add_argument("--hide-scrollbars")
        options.add_argument("--metrics-recording-only")
        options.add_argument("--no-crash-upload")
        options.add_argument("--disable-logging")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")

        # Random user agent
        user_agent = self.get_random_user_agent()
        options.add_argument(f"--user-agent={user_agent}")

        # Window size variations
        window_sizes = ["1920,1080", "1366,768", "1536,864", "1440,900", "1280,720"]
        window_size = random.choice(window_sizes)
        options.add_argument(f"--window-size={window_size}")

        # Language and locale
        options.add_argument("--lang=en-US,en")
        options.add_argument("--accept-lang=en-US,en")

        # Timezone
        options.add_argument("--timezone=America/New_York")

        # Disable images for faster loading
        options.add_argument("--disable-images")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-java")
        options.add_argument("--disable-extensions")

        # Experimental options
        options.add_experimental_option("prefs", {
            "profile.password_manager_enabled": False,
            "credentials_enable_service": False,
            "profile.default_content_setting_values.notifications": 2,
            "profile.managed_default_content_settings.images": 2,
            "profile.default_content_settings.popups": 0,
            "profile.managed_default_content_settings.media_stream": 2,
            "profile.managed_default_content_settings.geolocation": 2,
            "profile.default_content_settings.geolocation": 2,
            "profile.managed_default_content_settings.plugins": 2,
            "profile.default_content_settings.plugins": 2,
        })

        # Additional stealth options
        options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        options.add_experimental_option('useAutomationExtension', False)

        # Create undetected driver
        driver = uc.Chrome(options=options, version_main=120)

        # Execute comprehensive stealth scripts
        stealth_js = """
        // Remove all webdriver traces
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

        // Mock plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                { name: 'Chrome PDF Plugin', description: 'Portable Document Format', filename: 'internal-pdf-viewer' },
                { name: 'Chrome PDF Viewer', description: '', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
                { name: 'Native Client', description: '', filename: 'internal-nacl-plugin' }
            ]
        });

        // Mock languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en', 'es']
        });

        // Mock hardware concurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8
        });

        // Mock device memory
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8
        });

        // Mock platform
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });

        // Mock permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: 'denied' }) :
                originalQuery(parameters)
        );

        // Override iframe detection
        Object.defineProperty(HTMLIFrameElement.prototype, 'contentWindow', {
            get: function() { return window; }
        });

        Object.defineProperty(HTMLIFrameElement.prototype, 'contentDocument', {
            get: function() { return window.document; }
        });

        // Remove automation indicators
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_JSON;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Object;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Proxy;

        // Mock screen properties
        Object.defineProperty(screen, 'availHeight', { get: () => 1040 });
        Object.defineProperty(screen, 'availWidth', { get: () => 1920 });
        Object.defineProperty(screen, 'height', { get: () => 1080 });
        Object.defineProperty(screen, 'width', { get: () => 1920 });

        // Mock battery
        navigator.getBattery = () => Promise.resolve({
            charging: true,
            chargingTime: Infinity,
            dischargingTime: Infinity,
            level: 1
        });

        // Mock connection
        Object.defineProperty(navigator, 'connection', {
            get: () => ({
                effectiveType: '4g',
                rtt: 50,
                downlink: 2
            })
        });

        console.log('Ultra stealth mode activated');
        """

        driver.execute_script(stealth_js)

        # Set random viewport
        width = random.randint(1200, 1920)
        height = random.randint(800, 1080)
        driver.set_window_size(width, height)

        # Randomize window position
        driver.set_window_position(random.randint(0, 200), random.randint(0, 200))

        self.update_progress("driver_ready", "Ultra-stealth browser initialized", 10)
        return driver

    def human_like_delay(self, min_delay=1, max_delay=3):
        """Add sophisticated human-like delays"""
        delay = random.uniform(min_delay, max_delay)
        # Add micro-delays to make it more human-like
        for _ in range(random.randint(1, 3)):
            time.sleep(delay * 0.1)
            time.sleep(random.uniform(0.01, 0.05))
        time.sleep(delay)

    def simulate_realistic_behavior(self):
        """Simulate realistic human browsing behavior"""
        self.update_progress("behavior", "Simulating realistic human behavior", 15)

        # Random initial delay
        self.human_like_delay(2, 5)

        # Random mouse movements
        for _ in range(random.randint(5, 12)):
            x = random.randint(100, 1800)
            y = random.randint(100, 900)
            ActionChains(self.driver).move_by_offset(x, y).perform()
            self.human_like_delay(0.5, 1.5)

        # Random scrolling patterns
        for _ in range(random.randint(3, 8)):
            scroll_amount = random.randint(-800, 800)
            self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
            self.human_like_delay(1, 3)

        # Random short pauses
        for _ in range(random.randint(2, 5)):
            self.human_like_delay(0.5, 2)

    def advanced_cloudflare_bypass(self, timeout=180):
        """Advanced Cloudflare bypass with multiple techniques"""
        start_time = time.time()
        self.update_progress("cloudflare_bypass", "Starting advanced Cloudflare bypass", 20)

        bypass_attempts = 0
        max_attempts = 15

        while time.time() - start_time < timeout:
            try:
                page_source = self.driver.page_source

                # Check if still on challenge page
                if "Just a moment..." in page_source or "challenge-platform" in page_source or "cf-browser-verification" in page_source:
                    self.update_progress("cloudflare_wait", f"Cloudflare detected, bypass attempt {bypass_attempts + 1}", 25)
                    bypass_attempts += 1

                    if bypass_attempts < max_attempts:
                        # Technique 1: Direct checkbox interaction
                        try:
                            checkboxes = self.driver.find_elements(By.CSS_SELECTOR, 'input[type="checkbox"]')
                            for checkbox in checkboxes:
                                if checkbox.is_displayed():
                                    checkbox.click()
                                    self.update_progress("bypass_attempt", "Clicked checkbox", 30)
                                    time.sleep(2)
                                    break
                        except:
                            pass

                        # Technique 2: Turnstile specific
                        try:
                            turnstile_selectors = [
                                '.cf-turnstile-checkbox',
                                '#cf-challenge-running',
                                '.cf-challenge-checkbox',
                                '[data-sitekey]',
                                '.turnstile'
                            ]
                            for selector in turnstile_selectors:
                                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                                for elem in elements:
                                    if elem.is_displayed():
                                        elem.click()
                                        self.update_progress("bypass_attempt", f"Clicked {selector}", 32)
                                        time.sleep(3)
                                        break
                        except:
                            pass

                        # Technique 3: Form submission
                        try:
                            forms = self.driver.find_elements(By.TAG_NAME, 'form')
                            for form in forms:
                                if 'challenge' in form.get_attribute('action') or 'cf' in form.get_attribute('action'):
                                    form.submit()
                                    self.update_progress("bypass_attempt", "Submitted challenge form", 34)
                                    time.sleep(3)
                                    break
                        except:
                            pass

                        # Technique 4: JavaScript bypass attempts
                        try:
                            js_bypasses = [
                                "document.querySelector('input[type=\"checkbox\"]').click();",
                                "document.querySelector('.cf-turnstile-checkbox').click();",
                                "if(window.turnstile) { window.turnstile.reset(); }",
                                "document.dispatchEvent(new Event('DOMContentLoaded'));"
                            ]
                            for js in js_bypasses:
                                try:
                                    self.driver.execute_script(js)
                                    self.update_progress("bypass_attempt", f"Executed JS: {js[:30]}...", 36)
                                    time.sleep(2)
                                except:
                                    continue
                        except:
                            pass

                        # Technique 5: Wait and retry with different timing
                        wait_time = random.uniform(5, 15)
                        self.update_progress("bypass_wait", f"Waiting {wait_time:.1f}s before retry", 38)
                        time.sleep(wait_time)

                    else:
                        # Final attempt: Try to extract data anyway
                        self.update_progress("bypass_final", "Max attempts reached, trying direct extraction", 40)
                        return False

                else:
                    # Check if we're on the actual company page
                    current_url = self.driver.current_url
                    if ('organization' in current_url and 'crunchbase.com' in current_url) or \
                       ('window.__NUXT__' in page_source) or \
                       ('data-test="profile-name"' in page_source) or \
                       ('h1.cb-heading' in page_source):
                        self.update_progress("cloudflare_success", "Successfully bypassed Cloudflare", 45)
                        return True
                    else:
                        # Wait a bit more
                        time.sleep(2)

            except Exception as e:
                logger.debug(f"Bypass attempt error: {e}")
                time.sleep(1)

        self.update_progress("cloudflare_timeout", "Cloudflare bypass timeout", 40)
        return False

    def extract_company_data_advanced(self):
        """Advanced data extraction with multiple fallback methods"""
        self.update_progress("extraction", "Starting advanced data extraction", 50)

        data = {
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
            'key_people': 'N/A'
        }

        try:
            # Wait for content - ensure we're not on challenge page
            WebDriverWait(self.driver, 30).until(
                lambda driver: "Just a moment..." not in driver.page_source and "challenge-platform" not in driver.page_source
            )

            time.sleep(5)

            # Debug save
            page_source = self.driver.page_source
            with open('debug_page_source.html', 'w', encoding='utf-8') as f:
                f.write(page_source)

            # Company Name - enhanced selectors
            company_selectors = [
                'h1[data-test="profile-name"]',
                'h1.profile-name',
                '.profile-name h1',
                'h1.cb-heading',
                'h1.cb-text-color-heading',
                '[data-test="entity-name"]',
                '.entity-name',
                '.org-name h1',
                'h1',
                '.company-name',
                '.profile-header h1',
                '.identifier h1'
            ]

            for selector in company_selectors:
                try:
                    elements = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
                    )
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 2 and not text.isdigit() and 'crunchbase' not in text.lower():
                            data['company_name'] = text
                            self.update_progress("company_name", f"Found company name: {text}", 55)
                            break
                    if data['company_name'] != 'N/A':
                        break
                except:
                    continue

            # Location - enhanced selectors
            location_selectors = [
                '[data-test="location"]',
                '.location-info',
                '.profile-header .location',
                '.field-location',
                '.cb-location',
                '.org-location',
                '.headquarters',
                '.location',
                '.company-location'
            ]

            for selector in location_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 3 and any(char.isalpha() for char in text):
                            data['location'] = text
                            self.update_progress("location", f"Found location: {text}", 60)
                            break
                    if data['location'] != 'N/A':
                        break
                except:
                    continue

            # Description - enhanced selectors
            description_selectors = [
                '[data-test="description"]',
                '.description',
                '.profile-description',
                '.company-description',
                '.about-section p',
                '.field-description',
                '.cb-description',
                '.org-description',
                '.summary',
                '.overview',
                '.about',
                '.company-about p'
            ]

            for selector in description_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 20:
                            data['description'] = text
                            self.update_progress("description", f"Found description: {text[:50]}...", 65)
                            break
                    if data['description'] != 'N/A':
                        break
                except:
                    continue

            # Try to extract from JSON data in scripts
            self.extract_json_data(data)

            self.update_progress("extraction_complete", "Data extraction completed", 80)

        except Exception as e:
            logger.error(f"Error extracting data: {e}")
            self.update_progress("extraction_error", f"Error during extraction: {str(e)}", 0)

        return data

    def extract_json_data(self, data):
        """Extract additional data from JSON in script tags"""
        try:
            script_elements = self.driver.find_elements(By.TAG_NAME, 'script')
            for script in script_elements:
                script_content = script.get_attribute('innerHTML')
                if script_content and ('window.__NUXT__' in script_content or 'window.__INITIAL_STATE__' in script_content):
                    try:
                        if 'window.__NUXT__' in script_content:
                            start = script_content.find('window.__NUXT__=') + len('window.__NUXT__=') if 'window.__NUXT__=' in script_content else 0
                            end = script_content.find(';', start) if ';' in script_content[start:] else len(script_content)
                            json_str = script_content[start:end].strip()
                            if json_str.startswith('{') and json_str.endswith('}'):
                                nuxt_data = json.loads(json_str)
                                self.process_json_data(nuxt_data, data)
                                logger.info("Extracted NUXT JSON data")

                        elif 'window.__INITIAL_STATE__' in script_content:
                            start = script_content.find('window.__INITIAL_STATE__=') + len('window.__INITIAL_STATE__=') if 'window.__INITIAL_STATE__=' in script_content else 0
                            end = script_content.find(';', start) if ';' in script_content[start:] else len(script_content)
                            json_str = script_content[start:end].strip()
                            if json_str.startswith('{') and json_str.endswith('}'):
                                initial_data = json.loads(json_str)
                                self.process_json_data(initial_data, data)
                                logger.info("Extracted initial state JSON data")

                    except json.JSONDecodeError:
                        continue

        except Exception as e:
            logger.debug(f"Error extracting JSON data: {e}")

    def process_json_data(self, json_data, data):
        """Process extracted JSON data into our data structure"""
        try:
            if 'data' in json_data:
                company_data = json_data['data']
                if isinstance(company_data, dict):
                    # Founded date
                    if 'founded_on' in company_data and company_data['founded_on']:
                        data['founded_date'] = company_data['founded_on']
                        self.update_progress("founded_date", f"Found founded date: {data['founded_date']}", 82)

                    # Employee count
                    if 'num_employees_enum' in company_data and company_data['num_employees_enum']:
                        data['employee_count'] = company_data['num_employees_enum']
                        self.update_progress("employee_count", f"Found employee count: {data['employee_count']}", 84)

                    # Website
                    if 'homepage_url' in company_data and company_data['homepage_url']:
                        data['website'] = company_data['homepage_url']
                        self.update_progress("website", f"Found website: {data['website']}", 86)

                    # Industry
                    if 'categories' in company_data and company_data['categories']:
                        industries = [cat.get('name', '') for cat in company_data['categories'] if cat.get('name')]
                        if industries:
                            data['industry'] = ', '.join(industries)
                            self.update_progress("industry", f"Found industry: {data['industry']}", 88)

                    # Headquarters
                    if 'headquarters' in company_data and company_data['headquarters']:
                        hq = company_data['headquarters']
                        if isinstance(hq, dict):
                            city = hq.get('city', '')
                            region = hq.get('region', '')
                            country = hq.get('country', '')
                            hq_str = ', '.join(filter(None, [city, region, country]))
                            if hq_str:
                                data['headquarters'] = hq_str
                                self.update_progress("headquarters", f"Found headquarters: {data['headquarters']}", 90)

                    # Contact info
                    if 'contact_email' in company_data and company_data['contact_email']:
                        data['contact_info'] = company_data['contact_email']
                        self.update_progress("contact", f"Found contact email: {data['contact_info']}", 92)

                    # Social media
                    social_links = []
                    if company_data.get('linkedin'):
                        social_links.append(f"LinkedIn: {company_data['linkedin']}")
                    if company_data.get('twitter'):
                        social_links.append(f"Twitter: {company_data['twitter']}")
                    if company_data.get('facebook'):
                        social_links.append(f"Facebook: {company_data['facebook']}")
                    if social_links:
                        data['social_media'] = '; '.join(social_links)
                        self.update_progress("social_media", f"Found social media links", 94)

                    # Key people
                    if 'current_team' in company_data and company_data['current_team']:
                        people = []
                        for person in company_data['current_team'][:5]:
                            if isinstance(person, dict):
                                name = person.get('name', '')
                                title = person.get('title', '')
                                if name and title:
                                    people.append(f"{name} ({title})")
                                elif name:
                                    people.append(name)
                        if people:
                            data['key_people'] = '; '.join(people)
                            self.update_progress("key_people", f"Found {len(people)} key people", 96)

                    # Recent news
                    if 'news' in company_data and company_data['news']:
                        news_items = []
                        for news in company_data['news'][:3]:
                            if isinstance(news, dict):
                                title = news.get('title', '')
                                date = news.get('posted_on', '')
                                if title:
                                    if date:
                                        news_items.append(f"{title} ({date})")
                                    else:
                                        news_items.append(title)
                        if news_items:
                            data['recent_news'] = '; '.join(news_items)
                            self.update_progress("news", f"Found {len(news_items)} recent news items", 98)

        except Exception as e:
            logger.warning(f"Error processing JSON data: {e}")

    def scrape_company_advanced(self, url, retries=1):
        """Main advanced scraping function with maximum stealth and bypass techniques"""
        for attempt in range(retries + 1):
            try:
                self.update_progress("start", f"Starting advanced scrape for {url} (attempt {attempt + 1})", 0)

                # Create ultra-stealth driver
                self.driver = self.create_ultra_stealth_driver()

                # Navigate to page
                self.update_progress("navigate", f"Navigating to {url}", 12)
                self.driver.get(url)
                self.human_like_delay(3, 6)

                # Simulate realistic human behavior
                self.simulate_realistic_behavior()

                # Advanced Cloudflare bypass
                if not self.advanced_cloudflare_bypass(timeout=180):
                    self.update_progress("bypass_failed", "Cloudflare bypass failed, attempting direct extraction", 45)
                    # Continue anyway to try extracting what we can

                # Scroll to load content
                self.update_progress("scroll", "Scrolling to load content", 48)
                for i in range(3):
                    self.driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight/{3-i});")
                    self.human_like_delay(2, 4)

                # Extract data
                data = self.extract_company_data_advanced()

                # Save data
                self.update_progress("save", "Saving extracted data", 99)
                with open('company_data.json', 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)

                self.update_progress("complete", "Advanced scraping completed", 100)

                logger.info("Advanced scraping completed successfully")
                return data

            except Exception as e:
                logger.error(f"Error during advanced scraping attempt {attempt + 1}: {e}")
                self.update_progress("error", f"Error on attempt {attempt + 1}: {str(e)}", 0)

                if attempt < retries:
                    wait_time = 15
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
            'location': 'N/A',
            'description': 'N/A',
            'funding_details': 'N/A',
            'investors': 'N/A',
            'error': 'Failed to scrape after all retries'
        }

def scrape_crunchbase_company_advanced(url, progress_callback=None):
    """Wrapper function for advanced scraping"""
    scraper = AdvancedCrunchbaseScraper(progress_callback)
    return scraper.scrape_company_advanced(url)

if __name__ == "__main__":
    # Example usage
    urls = [
        "https://crunchbase.com/organization/uber",
    ]

    for url in urls:
        print(f"Advanced Scraping {url}...")
        result = scrape_crunchbase_company_advanced(url)
        print(f"Result: {result}")
        time.sleep(10)  # Longer delay between requests
