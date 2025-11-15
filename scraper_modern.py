"""
Modern Multi-Source Company Scraper using Playwright, Pydantic, and Async/Await
Upgraded version with latest technologies for better performance and reliability.
"""

import asyncio
import json
import re
from typing import Dict, List, Optional, Any
from pathlib import Path
from urllib.parse import urlparse, urljoin

import httpx
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from pydantic import BaseModel, Field
from loguru import logger
import aiofiles


class CompanyData(BaseModel):
    """Pydantic model for structured company data"""
    company_name: str = Field(default="N/A", description="Company name")
    location: str = Field(default="N/A", description="Headquarters location")
    description: str = Field(default="N/A", description="Company description")
    founded_date: str = Field(default="N/A", description="Founding date")
    employee_count: str = Field(default="N/A", description="Number of employees")
    website: str = Field(default="N/A", description="Official website")
    industry: str = Field(default="N/A", description="Industry sector")
    headquarters: str = Field(default="N/A", description="Headquarters address")
    contact_info: str = Field(default="N/A", description="Contact information")
    data_sources: List[str] = Field(default_factory=list, description="Sources of data")


class ScraperConfig(BaseModel):
    """Configuration for the scraper"""
    headless: bool = True
    timeout: int = 30000
    max_retries: int = 3
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    viewport: Dict[str, int] = Field(default_factory=lambda: {"width": 1920, "height": 1080})


class ModernCompanyScraper:
    """Modern async scraper using Playwright"""

    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or ScraperConfig()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.setup_logging()

    def setup_logging(self):
        """Setup structured logging with loguru"""
        logger.remove()  # Remove default handler
        logger.add(
            "scraper.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
            level="INFO",
            rotation="10 MB"
        )
        logger.add(
            lambda msg: print(msg, end=""),
            format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <level>{message}</level>",
            level="INFO"
        )

    async def __aenter__(self):
        """Async context manager entry"""
        await self.initialize_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.cleanup()

    async def initialize_browser(self):
        """Initialize Playwright browser with stealth settings"""
        logger.info("Initializing modern browser...")

        playwright = await async_playwright().start()

        self.browser = await playwright.chromium.launch(
            headless=self.config.headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-accelerated-2d-canvas",
                "--no-first-run",
                "--no-zygote",
                "--disable-gpu",
                "--disable-web-security",
                "--disable-features=VizDisplayCompositor"
            ]
        )

        self.context = await self.browser.new_context(
            user_agent=self.config.user_agent,
            viewport=self.config.viewport,
            ignore_https_errors=True
        )

        # Add stealth scripts
        await self.context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
        """)

        logger.info("Browser initialized successfully")

    async def cleanup(self):
        """Clean up browser resources"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        logger.info("Browser cleanup completed")

    async def create_page(self) -> Page:
        """Create a new page with common settings"""
        if not self.context:
            raise RuntimeError("Browser not initialized")

        page = await self.context.new_page()

        # Set default timeouts
        page.set_default_timeout(self.config.timeout)
        page.set_default_navigation_timeout(self.config.timeout)

        return page

    async def human_delay(self, min_ms: int = 1000, max_ms: int = 3000):
        """Add human-like delay"""
        delay = min_ms + (max_ms - min_ms) * asyncio.get_event_loop().time() % 1
        await asyncio.sleep(delay / 1000)

    async def scrape_linkedin(self, company_name: str) -> Dict[str, Any]:
        """Scrape company data from LinkedIn"""
        logger.info(f"Scraping LinkedIn for {company_name}")

        data = {}
        page = await self.create_page()

        try:
            linkedin_url = f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-')}"
            await page.goto(linkedin_url, wait_until="domcontentloaded")
            await self.human_delay(2000, 4000)

            # Wait for content to load
            await page.wait_for_load_state("networkidle")

            # Company name
            name_selectors = [
                'h1[data-test-id="hero-company-name"]',
                'h1.org-top-card-summary__title',
                '.org-top-card-summary__title h1'
            ]

            for selector in name_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        data['company_name_linkedin'] = await element.inner_text()
                        break
                except:
                    continue

            # Description
            desc_selectors = [
                'p[data-test-id="about-us__description"]',
                '.org-about-us-organization-description__text',
                '.pv-about__summary-text'
            ]

            for selector in desc_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        data['description_linkedin'] = (await element.inner_text())[:500]
                        break
                except:
                    continue

            # Industry and other info
            info_selectors = [
                '.org-top-card-summary-info-list__info-item',
                '.org-top-card-summary-info-list dd'
            ]

            for selector in info_selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        text = await element.inner_text()
                        text = text.strip()

                        if 'industry' in text.lower():
                            data['industry_linkedin'] = text.replace('Industry', '').strip()
                        elif 'employees' in text.lower():
                            data['employee_count_linkedin'] = text
                        elif any(city in text.lower() for city in ['san francisco', 'new york', 'london', 'berlin']):
                            data['headquarters_linkedin'] = text
                except:
                    continue

            # Website
            try:
                website_elem = await page.query_selector('a[data-test-id="org-top-card-summary__website"]')
                if website_elem:
                    href = await website_elem.get_attribute('href')
                    if href and 'linkedin.com' not in href:
                        data['website_linkedin'] = href
            except:
                pass

            logger.info(f"LinkedIn data extracted: {list(data.keys())}")

        except Exception as e:
            logger.error(f"Error scraping LinkedIn for {company_name}: {e}")
        finally:
            await page.close()

        return data

    async def scrape_wikipedia(self, company_name: str) -> Dict[str, Any]:
        """Scrape company data from Wikipedia"""
        logger.info(f"Scraping Wikipedia for {company_name}")

        data = {}
        page = await self.create_page()

        try:
            # Try different Wikipedia URL formats
            wiki_urls = [
                f"https://en.wikipedia.org/wiki/{company_name.replace(' ', '_')}",
                f"https://en.wikipedia.org/wiki/{company_name.replace(' ', '_')}_(company)"
            ]

            for wiki_url in wiki_urls:
                try:
                    await page.goto(wiki_url, wait_until="domcontentloaded")
                    await self.human_delay(1500, 2500)

                    # Check if page exists
                    if "Wikipedia does not have an article" in await page.content():
                        continue

                    await page.wait_for_load_state("networkidle")

                    # Company name
                    try:
                        title_elem = await page.query_selector('#firstHeading')
                        if title_elem:
                            data['company_name_wikipedia'] = await title_elem.inner_text()
                    except:
                        pass

                    # Get infobox data
                    try:
                        infobox = await page.query_selector('.infobox')
                        if infobox:
                            rows = await infobox.query_selector_all('tr')

                            for row in rows:
                                try:
                                    th = await row.query_selector('th')
                                    td = await row.query_selector('td')

                                    if th and td:
                                        label = (await th.inner_text()).strip().lower()
                                        value = (await td.inner_text()).strip()

                                        if 'industry' in label:
                                            data['industry_wikipedia'] = value
                                        elif 'founded' in label or 'founding' in label:
                                            data['founded_date_wikipedia'] = value
                                        elif 'headquarters' in label:
                                            data['headquarters_wikipedia'] = value
                                        elif 'employees' in label:
                                            data['employee_count_wikipedia'] = value
                                        elif 'website' in label:
                                            links = await td.query_selector_all('a')
                                            for link in links:
                                                href = await link.get_attribute('href')
                                                if href and 'wikipedia' not in href:
                                                    data['website_wikipedia'] = href
                                                    break
                                except:
                                    continue
                    except:
                        pass

                    # Get first paragraph as description
                    try:
                        first_para = await page.query_selector('#mw-content-text p:not(.mw-empty-elt)')
                        if first_para:
                            data['description_wikipedia'] = (await first_para.inner_text())[:500]
                    except:
                        pass

                    if data:
                        logger.info(f"Wikipedia data extracted: {list(data.keys())}")
                        break

                except Exception as e:
                    logger.warning(f"Error with Wikipedia URL {wiki_url}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error scraping Wikipedia for {company_name}: {e}")
        finally:
            await page.close()

        return data

    async def scrape_company_website(self, website_url: str) -> Dict[str, Any]:
        """Scrape company data from official website"""
        logger.info(f"Scraping company website: {website_url}")

        data = {}
        page = await self.create_page()

        try:
            await page.goto(website_url, wait_until="domcontentloaded")
            await self.human_delay(2000, 4000)
            await page.wait_for_load_state("networkidle")

            # Company name from title
            try:
                title = await page.title()
                if title and len(title) > 3:
                    data['company_name_website'] = title.split('|')[0].split('-')[0].strip()
            except:
                pass

            # Description from meta description
            try:
                meta_desc = await page.query_selector('meta[name="description"]')
                if meta_desc:
                    content = await meta_desc.get_attribute('content')
                    if content:
                        data['description_website'] = content
            except:
                pass

            # Look for "About Us" section
            about_selectors = [
                'a[href*="about"]', 'a[href*="About"]',
                '.about-us', '#about', '.about',
                '[data-section="about"]'
            ]

            for selector in about_selectors:
                try:
                    about_links = await page.query_selector_all(selector)
                    for link in about_links:
                        if await link.is_visible():
                            await link.click()
                            await self.human_delay(1500, 2500)

                            # Extract text from about page
                            paragraphs = await page.query_selector_all('p')
                            about_text = ""
                            for p in paragraphs[:5]:
                                text = await p.inner_text()
                                if len(text.strip()) > 50:
                                    about_text += text.strip() + " "

                            if about_text:
                                data['description_website'] = about_text.strip()[:1000]
                            break
                    if 'description_website' in data:
                        break
                except:
                    continue

            # Contact information
            contact_selectors = [
                'a[href*="contact"]', 'a[href*="Contact"]',
                '.contact', '#contact', '.contact-us'
            ]

            for selector in contact_selectors:
                try:
                    contact_links = await page.query_selector_all(selector)
                    for link in contact_links:
                        if await link.is_visible():
                            await link.click()
                            await self.human_delay(1500, 2500)

                            # Look for email
                            content = await page.content()
                            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                            emails = re.findall(email_pattern, content)
                            if emails:
                                data['contact_info_website'] = emails[0]
                            break
                    if 'contact_info_website' in data:
                        break
                except:
                    continue

            logger.info(f"Website data extracted: {list(data.keys())}")

        except Exception as e:
            logger.error(f"Error scraping website {website_url}: {e}")
        finally:
            await page.close()

        return data

    def aggregate_data(self, linkedin_data: Dict, wikipedia_data: Dict, website_data: Dict) -> CompanyData:
        """Aggregate data from multiple sources with intelligent merging"""
        logger.info("Aggregating data from all sources")

        aggregated = CompanyData()

        # Company name - prefer official sources
        name_sources = [
            website_data.get('company_name_website'),
            wikipedia_data.get('company_name_wikipedia'),
            linkedin_data.get('company_name_linkedin')
        ]

        for name in name_sources:
            if name and name != 'N/A' and len(name) > 2:
                aggregated.company_name = name
                break

        # Description - combine from multiple sources
        descriptions = []
        if website_data.get('description_website'):
            descriptions.append(f"Website: {website_data['description_website'][:300]}...")
        if wikipedia_data.get('description_wikipedia'):
            descriptions.append(f"Wikipedia: {wikipedia_data['description_wikipedia'][:300]}...")
        if linkedin_data.get('description_linkedin'):
            descriptions.append(f"LinkedIn: {linkedin_data['description_linkedin'][:300]}...")

        if descriptions:
            aggregated.description = ' | '.join(descriptions)

        # Website
        website_sources = [
            website_data.get('website_linkedin'),
            wikipedia_data.get('website_wikipedia')
        ]

        for website in website_sources:
            if website and website != 'N/A':
                aggregated.website = website
                break

        # Industry
        industry_sources = [
            linkedin_data.get('industry_linkedin'),
            wikipedia_data.get('industry_wikipedia')
        ]

        for industry in industry_sources:
            if industry and industry != 'N/A':
                aggregated.industry = industry
                break

        # Headquarters/Location
        location_sources = [
            linkedin_data.get('headquarters_linkedin'),
            wikipedia_data.get('headquarters_wikipedia')
        ]

        for location in location_sources:
            if location and location != 'N/A':
                aggregated.headquarters = location
                aggregated.location = location
                break

        # Founded date
        if wikipedia_data.get('founded_date_wikipedia'):
            aggregated.founded_date = wikipedia_data['founded_date_wikipedia']

        # Employee count
        employee_sources = [
            linkedin_data.get('employee_count_linkedin'),
            wikipedia_data.get('employee_count_wikipedia')
        ]

        for employees in employee_sources:
            if employees and employees != 'N/A':
                aggregated.employee_count = employees
                break

        # Contact info
        if website_data.get('contact_info_website'):
            aggregated.contact_info = website_data['contact_info_website']

        # Track data sources
        if linkedin_data:
            aggregated.data_sources.append('LinkedIn')
        if wikipedia_data:
            aggregated.data_sources.append('Wikipedia')
        if website_data:
            aggregated.data_sources.append('Company Website')

        return aggregated

    async def scrape_company_multisource(
        self,
        company_name: str,
        website_url: Optional[str] = None,
        retries: int = 3
    ) -> CompanyData:
        """Main multi-source scraping function with async/await"""
        logger.info(f"Starting multi-source scrape for {company_name}")

        for attempt in range(retries):
            try:
                all_data = {}

                # Scrape all sources concurrently
                tasks = [
                    self.scrape_linkedin(company_name),
                    self.scrape_wikipedia(company_name)
                ]

                if website_url:
                    tasks.append(self.scrape_company_website(website_url))

                logger.info(f"Starting concurrent scraping for attempt {attempt + 1}")
                results = await asyncio.gather(*tasks, return_exceptions=True)

                linkedin_data = results[0] if not isinstance(results[0], Exception) else {}
                wikipedia_data = results[1] if not isinstance(results[1], Exception) else {}
                website_data = results[2] if len(results) > 2 and not isinstance(results[2], Exception) else {}

                # Log any exceptions
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        source = ["LinkedIn", "Wikipedia", "Website"][i]
                        logger.warning(f"Error in {source} scraping: {result}")

                all_data.update(linkedin_data)
                all_data.update(wikipedia_data)
                all_data.update(website_data)

                # Aggregate data
                final_data = self.aggregate_data(linkedin_data, wikipedia_data, website_data)

                # Save data asynchronously
                await self.save_data(all_data, final_data)

                logger.info(f"Multi-source scraping completed for {company_name}")
                return final_data

            except Exception as e:
                logger.error(f"Error during multi-source scraping attempt {attempt + 1}: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(5)
                else:
                    return CompanyData(company_name="N/A", description=f"Failed after {retries} attempts")

        return CompanyData(company_name="N/A", description="All scraping attempts failed")

    async def save_data(self, raw_data: Dict, aggregated_data: CompanyData):
        """Save data to JSON files asynchronously"""
        logger.info("Saving extracted data")

        # Save raw data
        async with aiofiles.open('company_data_multisource.json', 'w', encoding='utf-8') as f:
            await f.write(json.dumps(raw_data, indent=4, ensure_ascii=False, default=str))

        # Save aggregated data
        async with aiofiles.open('company_data_aggregated.json', 'w', encoding='utf-8') as f:
            await f.write(aggregated_data.model_dump_json(indent=4))

    async def quick_test(self, company_name: str = "Apple_Inc.") -> Dict[str, Any]:
        """Quick test function to verify basic functionality"""
        logger.info(f"Running quick test for {company_name}")

        try:
            page = await self.create_page()
            await page.goto(f"https://en.wikipedia.org/wiki/{company_name}")
            await self.human_delay(2000, 3000)

            title = await page.title()
            await page.close()

            logger.info(f"Test successful - page title: {title}")
            return {"test": "successful", "title": title}

        except Exception as e:
            logger.error(f"Test failed: {e}")
            return {"test": "failed", "error": str(e)}


async def scrape_company_modern(
    company_name: str,
    website_url: Optional[str] = None,
    config: Optional[ScraperConfig] = None
) -> CompanyData:
    """Convenience function for modern scraping"""
    async with ModernCompanyScraper(config) as scraper:
        return await scraper.scrape_company_multisource(company_name, website_url)


if __name__ == "__main__":
    async def main():
        print("Testing modern multi-source scraper...")

        # Quick test
        config = ScraperConfig(headless=True)
        async with ModernCompanyScraper(config) as scraper:
            test_result = await scraper.quick_test("Apple_Inc.")
            print(f"Test result: {test_result}")

            if test_result.get("test") == "successful":
                print("Test passed! Running full multi-source scraper...")
                result = await scraper.scrape_company_multisource(
                    "uber",
                    "https://www.uber.com"
                )
                print(f"Result: {result.model_dump_json(indent=2)}")
            else:
                print("Test failed, not proceeding with full scrape.")

    asyncio.run(main())
