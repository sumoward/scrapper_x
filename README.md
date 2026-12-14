# X Profile Scraper

[![Tests](https://github.com/sumoward/scrapper_x/actions/workflows/tests.yml/badge.svg)](https://github.com/sumoward/scrapper_x/actions/workflows/tests.yml) [![Python](https://img.shields.io/badge/Python-Selenium-3776ab.svg)](pyproject.toml)

Export the posts that Chrome renders for one X (Twitter) profile. The script uses a dedicated local Chrome profile where you sign in yourself; it neither asks for nor stores your X credentials. It does not guarantee a complete history, extract media or expand truncated posts. Some tabs (notably likes) may be empty or unavailable to your account. Use it only for content you're authorized to access and in accordance with X's terms.

## Setup

Install Python 3.10 or newer and an up-to-date Google Chrome. In the repository, create a virtual environment and install the pinned Playwright dependency:

```sh
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install .
```

The exporter connects to installed Chrome; you don't need to download Playwright's browsers to run it.

## Start dedicated Chrome

On Windows, run `./launch_chrome.ps1` in PowerShell. It opens a separate Chrome profile under `%LOCALAPPDATA%\scrapper-x`.

On Linux, use:

```sh
google-chrome --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 \
  --user-data-dir="$HOME/.local/share/scrapper-x/chrome-profile"
```

On macOS, use:

```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 \
  --user-data-dir="$HOME/Library/Application Support/scrapper-x/chrome-profile"
```

You don’t need to close your regular Chrome windows. In the dedicated window, sign in at [x.com/login](https://x.com/login). Debugging permits local processes to control this browser and access its session, so never expose port 9222 or use your everyday Chrome profile. Close the dedicated instance after exporting; the profile retains the session on disk until you sign out or remove it.

## Export

```sh
python main.py @example --categories posts replies --max-scrolls 40
```

- Pass a handle, not a URL. By default the script attempts `posts`, `replies`, `highlights` and `likes`. To avoid unavailable tabs, select only those you can view.
- The script opens and closes only its own tab. It collects each post once per category while scrolling. The default limit is 100 scrolls per category; use `0` to collect only the initially rendered cards.
- Each invocation that connects successfully gets a fresh `tweets/run-…/` directory (or use `--output PATH` for a different parent). A category can produce `posts_short.txt` and `posts_long/long_tweet_XXXXXX.txt`, for example. Long text means more than 280 Python characters. Keep these files private if they contain nonpublic posts.
- Exit status `0` means each selected tab yielded posts; `1` means the connection or at least one tab failed or yielded no posts (other tabs can still be saved). Exit status `2` means invalid arguments. Check the console for warnings including redirects, unavailable tabs, and a stopped scroll at the configured limit.

## Tests

```sh
python -m playwright install chromium
python -m unittest discover -s tests -v
```

Tests use local HTML and mock profile navigation; they do not need an X account or contact X. To use an existing Chromium-compatible browser instead of downloading one, set `TEST_CHROMIUM_EXECUTABLE` to the executable path.

## Documentation

- [Project wiki](https://github.com/sumoward/scrapper_x/wiki)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)

## Licence

MIT — see [LICENSE](LICENSE).
