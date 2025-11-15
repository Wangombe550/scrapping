import json
import time
import logging
import random
import threading
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.options import Options
from fake_useragent import UserAgent
try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False
    print("Warning: pyautogui not available, skipping human behavior simulation")
import requests
from seleniumwire import webdriver as wire_webdriver

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    print("Warning: config.json not found, using default settings")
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

class CrunchbaseScraper:
    def __init__(self, progress_callback=None):
        self.ua = UserAgent()
        self.driver = None
        self.progress_callback = progress_callback
        self.scraper_config = config.get('scraper', {})

    def update_progress(self, step, message, percentage=None):
        """Update progress through callback if available"""
        if self.progress_callback:
            self.progress_callback(step, message, percentage)
        logger.info(f"Progress: {step} - {message}")

    def create_stealth_driver(self):
        """Create a highly stealthy Chrome driver with enhanced anti-detection"""
        self.update_progress("driver", "Creating stealth browser driver", 5)

        options = uc.ChromeOptions()

        # Essential stealth options - removed deprecated flags
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-renderer-backgrounding")
        options.add_argument("--disable-field-trial-config")
        options.add_argument("--disable-back-forward-cache")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--force-fieldtrials=*BackgroundTabOpening/*")
        options.add_argument("--disable-component-extensions-with-background-pages")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-images")
        options.add_argument("--disable-web-security")
        options.add_argument("--allow-running-insecure-content")

        # Realistic user agent
        user_agent = self.scraper_config.get('user_agent', "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        options.add_argument(f"--user-agent={user_agent}")

        # Window size and position to mimic real user
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--start-maximized")

        # Disable automation indicators
        options.add_experimental_option("prefs", {
            "profile.password_manager_enabled": False,
            "credentials_enable_service": False,
            "profile.default_content_setting_values.notifications": 2,
            "profile.managed_default_content_settings.images": 2,
            "profile.default_content_settings.popups": 0,
            "profile.managed_default_content_settings.media_stream": 2,
        })

        # Additional stealth options
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        # Create undetected driver
        driver = uc.Chrome(options=options, headless=self.scraper_config.get('headless', False))

        # Execute comprehensive stealth scripts
        stealth_js = """
        // Remove webdriver property
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
        });

        // Mock languages and plugins
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
        });

        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });

        // Mock permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );

        // Mock hardware concurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8,
        });

        // Mock device memory
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8,
        });

        // Override iframe detection
        Object.defineProperty(HTMLIFrameElement.prototype, 'contentWindow', {
            get: function() {
                return window;
            }
        });

        // Override iframe content document
        Object.defineProperty(HTMLIFrameElement.prototype, 'contentDocument', {
            get: function() {
                return window.document;
            }
        });

        // Additional stealth measures
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_JSON;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Object;
        delete window.cdc_adoQpoasnfa76pfcZLmcfl_Proxy;
        """

        driver.execute_script(stealth_js)

        # Set random viewport
        width = random.randint(1200, 1920)
        height = random.randint(800, 1080)
        driver.set_window_size(width, height)

        # Randomize window position
        driver.set_window_position(random.randint(0, 100), random.randint(0, 100))

        self.update_progress("driver_ready", "Browser driver initialized successfully", 10)
        return driver

    def human_like_delay(self, min_delay=None, max_delay=None):
        """Add human-like random delays"""
        if min_delay is None:
            min_delay = self.scraper_config['human_like_delays']['min']
        if max_delay is None:
            max_delay = self.scraper_config['human_like_delays']['max']
        time.sleep(random.uniform(min_delay, max_delay))

    def simulate_human_behavior(self):
        """Simulate human-like mouse movements and scrolling"""
        if not PYAUTOGUI_AVAILABLE:
            return

        try:
            self.update_progress("human_behavior", "Simulating human behavior", 15)
            # Random mouse movements
            for _ in range(random.randint(3, 8)):
                x = random.randint(100, 1800)
                y = random.randint(100, 900)
                pyautogui.moveTo(x, y, duration=random.uniform(0.5, 2.0))
                time.sleep(random.uniform(0.1, 0.5))

            # Random scrolling
            for _ in range(random.randint(2, 5)):
                scroll_amount = random.randint(-500, 500)
                pyautogui.scroll(scroll_amount)
                time.sleep(random.uniform(0.5, 1.5))

        except Exception as e:
            logger.warning(f"Could not simulate human behavior: {e}")

    def wait_for_cloudflare_bypass(self, timeout=None):
        """Wait for Cloudflare challenge to be bypassed - optimized for speed"""
        if timeout is None:
            timeout = 60  # Increased timeout for better bypass

        start_time = time.time()
        self.update_progress("cloudflare_check", "Checking for Cloudflare protection", 20)

        bypass_attempts = 0
        max_attempts = 5  # Increased attempts

        while time.time() - start_time < timeout:
            try:
                page_source = self.driver.page_source

                # Quick check if still on challenge page
                if "Just a moment..." in page_source or "challenge-platform" in page_source or "cf-browser-verification" in page_source:
                    self.update_progress("cloudflare_wait", f"Cloudflare challenge detected, attempt {bypass_attempts + 1}", 25)
                    bypass_attempts += 1

                    if bypass_attempts < max_attempts:
                        # Enhanced bypass attempt
                        try:
                            # Try to find and click any checkbox immediately
                            js_bypass = """
                            // Try to find and click any checkbox immediately
                            var checkboxes = document.querySelectorAll('input[type="checkbox"]');
                            for (var i = 0; i < checkboxes.length; i++) {
                                if (checkboxes[i].offsetParent !== null) {
                                    checkboxes[i].click();
                                    console.log('Fast bypass: clicked checkbox');
                                    break;
                                }
                            }

                            // Try turnstile specific
                            var turnstile = document.querySelector('.cf-turnstile-checkbox, #cf-challenge-running, .cf-challenge-checkbox');
                            if (turnstile && turnstile.offsetParent !== null) {
                                turnstile.click();
                                console.log('Fast bypass: clicked turnstile');
                            }

                            // Try to submit form if available
                            var forms = document.querySelectorAll('form');
                            for (var i = 0; i < forms.length; i++) {
                                if (forms[i].action && forms[i].action.includes('challenge')) {
                                    forms[i].submit();
                                    console.log('Fast bypass: submitted form');
                                    break;
                                }
                            }
                            """
                            self.driver.execute_script(js_bypass)
                            time.sleep(3)  # Wait for potential redirect
                        except Exception as e:
                            logger.debug(f"Fast bypass failed: {e}")

                    time.sleep(5)  # Wait between attempts
                    continue

                # Check if we're on the actual company page
                if ('window.__NUXT__' in page_source or 'data-test="profile-name"' in page_source or
                    'h1.cb-heading' in page_source or 'organization' in self.driver.current_url):
                    self.update_progress("cloudflare_success", "Cloudflare challenge bypassed successfully", 40)
                    return True

                time.sleep(2)

            except Exception as e:
                logger.debug(f"Error checking Cloudflare status: {e}")
                time.sleep(1)

        # If we can't bypass, try to extract what we can from the challenge page
        self.update_progress("cloudflare_timeout", "Cloudflare bypass timeout - attempting direct extraction", 35)
        return False

    def extract_company_data(self):
        """Extract comprehensive company data"""
        self.update_progress("data_extraction", "Starting data extraction", 50)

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
            WebDriverWait(self.driver, self.scraper_config['page_load_timeout']).until(
                lambda driver: "Just a moment..." not in driver.page_source and "challenge-platform" not in driver.page_source
            )

            # Additional wait for page to fully load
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

            # Funding Details - enhanced selectors
            funding_selectors = [
                '[data-test*="funding"]',
                '.funding-section',
                '.funding-rounds',
                '.field-funding',
                '.funding-info',
                '.cb-funding',
                '.investment-rounds',
                '.funding-history',
                '.funding',
                '.financials'
            ]

            funding_text = ""
            for selector in funding_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 5:
                            funding_text += text + " "
                except:
                    continue

            if funding_text.strip():
                data['funding_details'] = funding_text.strip()
                self.update_progress("funding", f"Found funding details: {data['funding_details'][:50]}...", 70)

            # Investors - enhanced selectors
            investor_selectors = [
                '[data-test*="investor"]',
                '.investors-section',
                '.investor-list',
                '.field-investors',
                '.investors-info',
                '.cb-investors',
                '.backers',
                '.investors',
                '.investor'
            ]

            investors_text = ""
            for selector in investor_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 3:
                            investors_text += text + " "
                except:
                    continue

            if investors_text.strip():
                data['investors'] = investors_text.strip()
                self.update_progress("investors", f"Found investors: {data['investors'][:50]}...", 75)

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
                if script_content and ('window.__NUXT__' in script_content or 'window.__INITIAL_STATE__' in script_content or 'application/json' in script_content):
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
                    if 'linkedin' in company_data and company_data['linkedin']:
                        social_links.append(f"LinkedIn: {company_data['linkedin']}")
                    if 'twitter' in company_data and company_data['twitter']:
                        social_links.append(f"Twitter: {company_data['twitter']}")
                    if 'facebook' in company_data and company_data['facebook']:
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

    def scrape_company(self, url, retries=None):
        """Main scraping function with progress tracking - optimized for speed"""
        if retries is None:
            retries = 1  # Reduced retries for speed

        for attempt in range(retries + 1):
            try:
                self.update_progress("start", f"Starting scrape for {url} (attempt {attempt + 1})", 0)

                # Create stealth driver
                self.driver = self.create_stealth_driver()

                # Navigate to page
                self.update_progress("navigate", f"Navigating to {url}", 12)
                self.driver.get(url)
                self.human_like_delay(1, 2)

                # Skip human behavior simulation for speed
                # self.simulate_human_behavior()

                # Wait for and bypass Cloudflare with longer timeout
                if not self.wait_for_cloudflare_bypass(timeout=60):  # Longer timeout
                    # If Cloudflare bypass fails, try to extract data anyway
                    self.update_progress("cloudflare_failed", "Cloudflare bypass failed - attempting direct extraction", 35)
                    data = self.extract_company_data()
                    if data and data.get('company_name') != 'N/A':
                        self.update_progress("partial_success", "Partial data extracted despite Cloudflare", 80)
                        return data
                    else:
                        raise Exception("Failed to bypass Cloudflare and no data extracted")

                # Quick scroll to load minimal content
                self.update_progress("scroll", "Quick scroll to load content", 45)
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
                time.sleep(1)

                # Extract data
                data = self.extract_company_data()

                # Save data
                self.update_progress("save", "Saving extracted data", 99)
                with open('company_data.json', 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)

                self.update_progress("complete", "Scraping completed successfully", 100)

                logger.info("Scraping completed successfully")
                return data

            except Exception as e:
                logger.error(f"Error during scraping attempt {attempt + 1}: {e}")
                self.update_progress("error", f"Error on attempt {attempt + 1}: {str(e)}", 0)

                if attempt < retries:
                    wait_time = 5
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

def scrape_crunchbase_company(url, progress_callback=None):
    """Wrapper function for backward compatibility"""
    scraper = CrunchbaseScraper(progress_callback)
    return scraper.scrape_company(url)

if __name__ == "__main__":
    # Example URLs - you can add more or read from a list
    urls = [
        "https://crunchbase.com/organization/uber",
        # Add more URLs here
    ]

    for url in urls:
        scrape_crunchbase_company(url)
        time.sleep(2)  # Delay between requests to avoid rate limiting
