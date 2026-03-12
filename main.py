"""
This script scrapes tweets, replies, highlights, and likes from a specified
Twitter profile using Playwright.

It connects to an existing browser instance, navigates to each specified page,
scrapes all content, and saves the results into category-specific files.
"""
import asyncio
import os
import logging
from playwright.async_api import async_playwright, Page

# --- Setup Logging ---
# The format includes asctime, which adds a timestamp to every log message.
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("scraper.log", mode='w'), # Overwrite log file each run
        logging.StreamHandler()
    ]
)

async def scrape_page_for_tweets(page: Page) -> list:
    """Scrolls through a page, extracts tweet details, and returns them."""
    logging.info(f"Scraping page: {page.url}")
    
    # --- Scrolling to load all content ---
    logging.info("Starting scroll loop to load all content...")
    last_height = await page.evaluate("document.body.scrollHeight")
    while True:
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(2500) # Wait for content to load
        new_height = await page.evaluate("document.body.scrollHeight")
        if new_height == last_height:
            logging.info("Finished scrolling. Reached bottom of the page.")
            break
        last_height = new_height

    # --- Extracting tweet articles ---
    logging.info("Extracting tweet details from the page...")
    articles = await page.query_selector_all('article')
    logging.info(f"Found {len(articles)} tweet articles on this page.")
    
    tweet_data = []
    processed_count = 0
    for article in articles:
        processed_count += 1
        time_element = await article.query_selector('time')
        if not time_element:
            logging.warning(f"Skipping article {processed_count}/{len(articles)} because it has no timestamp.")
            continue

        timestamp = await time_element.get_attribute('datetime')
        text_element = await article.query_selector('div[lang]')
        text = await text_element.inner_text() if text_element else ""

        tweet_data.append({
            'text': text,
            'timestamp': timestamp,
        })
        
        if processed_count % 20 == 0:
            logging.info(f"Extraction progress: Processed {processed_count}/{len(articles)} articles...")

    logging.info(f"Finished processing {len(articles)} articles. Extracted {len(tweet_data)} valid tweets.")
    return tweet_data

def save_tweets(tweets: list, category: str):
    """Saves a list of tweets into category-specific files."""
    if not tweets:
        logging.info(f"No new tweets to save for category '{category}'.")
        return

    logging.info(f"Saving {len(tweets)} tweets for category: {category}")
    
    long_tweet_dir = f"tweets/{category}_long"
    if not os.path.exists(long_tweet_dir):
        os.makedirs(long_tweet_dir)

    short_tweets_list = []
    long_tweets_count = 0

    for tweet in tweets:
        safe_timestamp = tweet['timestamp'].replace(':', '-').replace('T', '_').replace('Z', '')
        content = f"Timestamp: {tweet['timestamp']}\n{tweet['text']}\n{'-'*20}\n"

        if len(tweet['text']) > 280:
            file_path = f"{long_tweet_dir}/long_tweet_{safe_timestamp}.txt"
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            long_tweets_count += 1
        else:
            short_tweets_list.append(content)

    if short_tweets_list:
        with open(f"tweets/{category}_short.txt", "w", encoding="utf-8") as f:
            f.writelines(short_tweets_list)
    
    logging.info(f"Saved {long_tweets_count} long tweets for '{category}'.")
    logging.info(f"Saved {len(short_tweets_list)} short tweets for '{category}'.")


async def main():
    """
    Connects to a browser, navigates to different profile sections,
    scrapes tweets, and saves them.
    """
    logging.info("Starting scraper...")
    
    profile_url = "https://x.com/Dr_Gingerballs"
    urls_to_scrape = {
        "posts": profile_url,
        "replies": f"{profile_url}/with_replies",
        "highlights": f"{profile_url}/highlights",
        "likes": f"{profile_url}/likes"
    }
    
    async with async_playwright() as p:
        try:
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            page = browser.contexts[0].pages[0]
            logging.info("Successfully connected to existing browser.")
        except Exception as e:
            logging.error(f"Could not connect to browser. Is it running in debug mode? Error: {e}")
            return

        logging.info(f"Preparing to scrape {len(urls_to_scrape)} categories...")
        for category, url in urls_to_scrape.items():
            try:
                logging.info(f"--- Starting category: {category} ---")
                await page.goto(url)
                await page.wait_for_timeout(3000)
                
                tweets_from_page = await scrape_page_for_tweets(page)
                save_tweets(tweets_from_page, category)
                logging.info(f"--- Finished category: {category} ---")

            except Exception as e:
                logging.error(f"Failed to scrape or save for category '{category}' at {url}. Error: {e}")

    logging.info("Scraping complete.")

if __name__ == '__main__':
    asyncio.run(main())
