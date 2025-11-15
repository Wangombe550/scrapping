import json
import time
import logging
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def scrape_crunchbase_company(url):
    # Initialize undetected Chrome driver
    options = uc.ChromeOptions()
    # options.add_argument("--headless")  # Uncomment for headless mode
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = uc.Chrome(options=options)

    try:
        logger.info(f"Navigating to {url}")
        driver.get(url)

        # Wait for page to load
        WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.TAG_NAME, 'body')))
        time.sleep(15)  # Increased wait time for dynamic content

        # Check if Cloudflare challenge is present
        if "Just a moment..." in driver.page_source or "challenge-platform" in driver.page_source:
            logger.info("Cloudflare challenge detected. Waiting for it to resolve...")
            WebDriverWait(driver, 120).until(
                lambda d: "Just a moment..." not in d.page_source and "challenge-platform" not in d.page_source
            )
            time.sleep(5)

        # Scroll down to load more content
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(5)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(5)

        # Try to click on any "Load More" or expand buttons if they exist
        try:
            load_more_buttons = driver.find_elements(By.CSS_SELECTOR, 'button[data-test*="load"], .load-more, .expand, button[aria-label*="load"], button[aria-label*="expand"]')
            for button in load_more_buttons:
                try:
                    button.click()
                    time.sleep(3)
                except:
                    continue
        except:
            pass

        # Take a screenshot for debugging
        driver.save_screenshot('debug_screenshot_undetected.png')
        logger.info("Screenshot saved as debug_screenshot_undetected.png")

        # Print page source for debugging
        page_source = driver.page_source
        with open('page_source_undetected.html', 'w', encoding='utf-8') as f:
            f.write(page_source)
        logger.info("Page source saved as page_source_undetected.html")

        # Extract data using more robust selectors (based on actual Crunchbase page structure)
        data = {}

        # Company name - try multiple selectors
        try:
            company_name_selectors = [
                'h1.profile-name',
                'h1[data-test="profile-name"]',
                '.profile-name h1',
                'h1',
                '.company-name',
                '[data-test="company-name"]'
            ]
            company_name_element = None
            for selector in company_name_selectors:
                try:
                    company_name_element = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    break
                except:
                    continue

            if company_name_element:
                data['company_name'] = company_name_element.text.strip()
                logger.info(f"Found company name: {data['company_name']}")
            else:
                data['company_name'] = 'N/A'
        except Exception as e:
            data['company_name'] = 'N/A'
            logger.warning(f"Could not extract company name: {e}")

        # Location - try multiple selectors
        try:
            location_selectors = [
                '.location-info',
                '.profile-header .location',
                '[data-test="location"]',
                '.location',
                '.company-location',
                '.field-location'
            ]
            location_element = None
            for selector in location_selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 2:  # Avoid empty or single char
                            location_element = elem
                            break
                    if location_element:
                        break
                except:
                    continue

            if location_element:
                data['location'] = location_element.text.strip()
                logger.info(f"Found location: {data['location']}")
            else:
                data['location'] = 'N/A'
        except Exception as e:
            data['location'] = 'N/A'
            logger.warning(f"Could not extract location: {e}")

        # Description - try multiple selectors
        try:
            description_selectors = [
                '.description',
                '.profile-description',
                '[data-test="description"]',
                '.company-description',
                '.about-section p',
                '.field-description'
            ]
            description_element = None
            for selector in description_selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 10:  # Substantial description
                            description_element = elem
                            break
                    if description_element:
                        break
                except:
                    continue

            if description_element:
                data['description'] = description_element.text.strip()
                logger.info(f"Found description: {data['description'][:50]}...")
            else:
                data['description'] = 'N/A'
        except Exception as e:
            data['description'] = 'N/A'
            logger.warning(f"Could not extract description: {e}")

        # Funding details - try multiple selectors
        try:
            funding_selectors = [
                '.funding-section',
                '.funding-rounds',
                '[data-test*="funding"]',
                '.field-funding',
                '.funding-info'
            ]
            funding_text = ""
            for selector in funding_selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 5:
                            funding_text += text + " "
                except:
                    continue

            data['funding_details'] = funding_text.strip() if funding_text.strip() else 'N/A'
            if data['funding_details'] != 'N/A':
                logger.info(f"Found funding details: {data['funding_details'][:50]}...")
        except Exception as e:
            data['funding_details'] = 'N/A'
            logger.warning(f"Could not extract funding details: {e}")

        # Investors - try multiple selectors
        try:
            investor_selectors = [
                '.investors-section',
                '.investor-list',
                '[data-test*="investor"]',
                '.field-investors',
                '.investors-info'
            ]
            investors_text = ""
            for selector in investor_selectors:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if text and len(text) > 3:
                            investors_text += text + " "
                except:
                    continue

            data['investors'] = investors_text.strip() if investors_text.strip() else 'N/A'
            if data['investors'] != 'N/A':
                logger.info(f"Found investors: {data['investors'][:50]}...")
        except Exception as e:
            data['investors'] = 'N/A'
            logger.warning(f"Could not extract investors: {e}")

        # Save to JSON
        with open('company_data_undetected.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

        logger.info("Data extracted and saved to company_data_undetected.json")
        print(json.dumps(data, indent=4))

    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        print(f"Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    # Example URLs - you can add more or read from a list
    urls = [
        "https://crunchbase.com/organization/uber",
        # Add more URLs here
    ]

    for url in urls:
        scrape_crunchbase_company(url)
        time.sleep(2)  # Delay between requests to avoid rate limiting
