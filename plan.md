# Twitter Scraper

This project contains a Python script to scrape tweets from a specific Twitter account using Playwright.

## Plan

### 1. Project Setup

*   **Install Python:** Make sure you have a recent version of Python installed.
*   **Install Playwright:**
    ```bash
    pip install playwright
    playwright install
    ```
*   **Project Structure:**
    ```
    /scrapper_x
    |-- main.py
    |-- tweets/
    |-- README.md
    ```

### 2. Scraping Logic

The `main.py` script will perform the following actions:

1.  **Launch Browser:** Use Playwright to launch a headless browser.
2.  **Navigate to Profile:** Go to the target Twitter profile: `https://x.com/Dr_Gingerballs`.
3.  **Load All Tweets:**
    *   Continuously scroll down the page to dynamically load all of the user's tweets.
    *   Wait for the page to settle after each scroll to ensure all content is loaded.
4.  **Extract Tweet Data:**
    *   Iterate over each tweet element on the page.
    *   For each tweet, extract the main text content and the timestamp.

### 3. Storing the Tweets

*   A `tweets/` directory will be created to store the scraped data.
*   **Long Tweets:** If a tweet's text is longer than 280 characters, it will be saved in its own individual file. The filename will be based on the tweet's timestamp (e.g., `2023-10-27T10:30:00.txt`).
*   **Short Tweets:** All shorter tweets will be appended to a single file named `short_tweets.txt`. Each entry in this file will be prefixed with its timestamp.

This approach will allow for efficient storage and easy retrieval of the scraped tweets.
