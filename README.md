# Twitter Profile Scraper

This project provides a Python script to scrape a complete Twitter (X.com) profile, including their posts, replies, highlights, and likes. It uses Playwright to connect to a live browser session, ensuring it can handle dynamic, modern web pages that require logins.

The script is designed to be robust, with detailed logging and a structured output format.

## Features

- **Comprehensive Scraping**: Gathers data from the user's main timeline, replies, highlights, and likes.
- **Login-Friendly**: Connects to an existing browser session, allowing you to manually log in first.
- **Structured Output**: Saves tweets into separate, clearly-labeled files based on their category (posts, replies, etc.).
- **Detailed Logging**: Provides real-time feedback on the scraping process and creates a `scraper.log` file for review.
- **Smart Filtering**: Ignores tweets that don't have a timestamp, ensuring data quality.

## How to Use This Script: A Step-by-Step Workflow

Follow these instructions to set up and run the scraper from scratch.

### Step 1: Initial Project Setup

First, you need to set up the Python environment and install the required packages.

1.  **Install Python**: Ensure you have Python 3.8 or newer installed on your system.
2.  **Create a Virtual Environment**: Open a terminal in the project directory and run:
    ```bash
    python -m venv .venv
    ```
3.  **Activate the Virtual Environment**:
    - On Windows: `.\.venv\Scripts\activate`
    - On macOS/Linux: `source .venv/bin/activate`
4.  **Install Dependencies**: Install the necessary packages from the `requirements.txt` file.
    ```bash
    pip install -r requirements.txt
    ```
5.  **Install Playwright Browsers**: This is a one-time setup that downloads the browser binaries Playwright needs.
    ```bash
    playwright install
    ```

### Step 2: Launching the Browser in Debug Mode

To allow the script to connect to your browser, you must launch it in a special debug mode.

1.  **IMPORTANT: Close All Chrome Windows**: Before proceeding, make sure every Google Chrome window is closed. For best results, open your system's Task Manager or Activity Monitor and end any lingering `chrome.exe` or `Google Chrome` processes.
2.  **Run the Launch Script**: This project includes a helper script to do this for you. In your terminal, run:
    ```powershell
    # On Windows (using PowerShell)
    .\launch_chrome.ps1
    ```
    This will open a new, clean Chrome window that is ready for the scraper to connect to.

### Step 3: Log In to Twitter (X.com)

In the new Chrome window that just opened, navigate to `https://x.com/login` and log in with your account. This is a crucial step.

### Step 4: Run the Scraper

Once you are logged in, you can run the main Python script.

1.  **Navigate to the Target Profile**: In the same browser window, go to the profile you want to scrape (e.g., `https://x.com/Dr_Gingerballs`).
2.  **Run the Python Script**: Go back to your IDE or terminal (which should still have the virtual environment active) and run the main script:
    ```bash
    python main.py
    ```
3.  **Monitor the Progress**: You will see detailed logs in your terminal as the script connects to the browser, navigates to the different categories (posts, replies, etc.), scrolls, and saves the data.

### Step 5: Check the Output

Once the script finishes, you will find the scraped data in the `tweets/` directory. The files will be organized by category and length, for example:

- `tweets/posts_short.txt`
- `tweets/posts_long/`
- `tweets/replies_short.txt`
- `tweets/replies_long/`
- ...and so on.

A detailed log file named `scraper.log` will also be available in the root directory for you to review the entire process.
