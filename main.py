"""Export rendered posts from one X profile using a local Chrome session."""

import argparse
import asyncio
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp
from urllib.parse import urlsplit

from playwright.async_api import Error, Page, TimeoutError, async_playwright

LOG = logging.getLogger(__name__)
CDP_ENDPOINT = "http://127.0.0.1:9222"
CATEGORIES = {"posts": "", "replies": "/with_replies", "highlights": "/highlights", "likes": "/likes"}
RESERVED_ROUTES = frozenset(
    {
        "about", "account", "compose", "download", "explore", "hashtag", "help", "home",
        "i", "intent", "jobs", "login", "logout", "messages", "notifications", "privacy",
        "search", "settings", "share", "signup", "tos",
    }
)
TIMEOUT_MS = 15_000
CARD_SELECTOR = 'article[data-testid="tweet"]'
STATUS_PATH = re.compile(r"/[a-zA-Z0-9_]+/status/([0-9]+)/?")


@dataclass(frozen=True)
class Post:
    timestamp: str
    text: str


async def scrape_posts(page: Page, max_scrolls: int) -> list[Post]:
    cards = page.locator(CARD_SELECTOR)
    try:
        await cards.first.wait_for(state="attached", timeout=TIMEOUT_MS)
    except TimeoutError:
        return []

    posts: dict[str, Post] = {}
    previous_height = None
    idle = 0
    for step in range(max_scrolls + 1):
        count = len(posts)
        for path, timestamp, body in await cards.evaluate_all(
            """cards => cards.flatMap(card => {
                const time = card.querySelector('time[datetime]');
                const link = time?.closest('a[href]');
                if (!link) return [];
                const url = new URL(link.href);
                if (url.origin !== 'https://x.com') return [];
                const body = card.querySelector('[data-testid="tweetText"]');
                return [[url.pathname, time.getAttribute('datetime'), body?.innerText ?? '']];
            })"""
        ):
            match = STATUS_PATH.fullmatch(path)
            if match and timestamp:
                posts.setdefault(match[1], Post(timestamp, body))

        height, position, viewport = await page.evaluate(
            "() => [document.documentElement.scrollHeight, window.scrollY, window.innerHeight]"
        )
        if height == previous_height and len(posts) == count and position + viewport >= height - 2:
            idle += 1
        else:
            idle = 0
        if idle >= 3:
            break
        if step == max_scrolls:
            LOG.info("Reached the scroll limit (%d); the export may be incomplete.", max_scrolls)
            break
        previous_height = height
        await page.evaluate("window.scrollBy(0, Math.max(1, Math.floor(window.innerHeight * 0.8)))")
        await page.wait_for_timeout(1_000)
    return list(posts.values())


def save_posts(posts: list[Post], category: str, directory: Path) -> None:
    short_posts = []
    long_directory = directory / f"{category}_long"
    for index, post in enumerate(posts, 1):
        content = f"Timestamp: {post.timestamp}\n{post.text}\n{'-' * 20}\n"
        if len(post.text) > 280:
            long_directory.mkdir(exist_ok=True)
            (long_directory / f"long_tweet_{index:06}.txt").write_text(content, encoding="utf-8")
        else:
            short_posts.append(content)
    if short_posts:
        (directory / f"{category}_short.txt").write_text("".join(short_posts), encoding="utf-8")


def on_requested_tab(page: Page, expected_path: str) -> bool:
    current_url = urlsplit(page.url)
    return (
        current_url.scheme == "https"
        and current_url.netloc == "x.com"
        and current_url.path.rstrip("/").lower() == expected_path.lower()
    )


async def export_profile(args: argparse.Namespace) -> int:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(CDP_ENDPOINT, timeout=TIMEOUT_MS)
        if not browser.contexts:
            LOG.error("Chrome has no browser context. Restart it with the documented profile.")
            return 1

        args.output.mkdir(parents=True, exist_ok=True)
        directory = Path(mkdtemp(prefix="run-", dir=args.output))
        LOG.info("Export directory: %s", directory)
        page = await browser.contexts[0].new_page()
        page.set_default_timeout(TIMEOUT_MS)
        failed = False
        try:
            for category in args.categories:
                expected_path = f"/{args.handle}{CATEGORIES[category]}"
                try:
                    response = await page.goto(
                        f"https://x.com{expected_path}", wait_until="domcontentloaded"
                    )
                    if response is not None and not response.ok:
                        LOG.warning("%s: HTTP %d.", category, response.status)
                        failed = True
                        continue
                    if not on_requested_tab(page, expected_path):
                        LOG.warning("%s: redirected off the requested tab. Check your X login.", category)
                        failed = True
                        continue
                    posts = await scrape_posts(page, args.max_scrolls)
                    if not on_requested_tab(page, expected_path):
                        LOG.warning("%s: redirected off the requested tab. Check your X login.", category)
                        failed = True
                        continue
                    if not posts:
                        LOG.warning("%s: no posts found; the tab may be empty, unavailable or changed.", category)
                        failed = True
                        continue
                    save_posts(posts, category, directory)
                    LOG.info("%s: exported %d posts.", category, len(posts))
                except (Error, OSError) as error:
                    LOG.error("%s: export failed: %s", category, error)
                    failed = True
        finally:
            await page.close()
    return int(failed)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("handle", help="X handle, with or without a leading @")
    parser.add_argument(
        "--categories", nargs="+", choices=tuple(CATEGORIES), default=list(CATEGORIES),
        metavar="CATEGORY", help="tabs to export: %(choices)s (default: all four)",
    )
    parser.add_argument("--max-scrolls", type=int, default=100, help="scrolls per tab (default: %(default)s)")
    parser.add_argument("--output", type=Path, default=Path("tweets"), help="parent directory for exports")
    args = parser.parse_args(argv)
    args.handle = args.handle.removeprefix("@")
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,15}", args.handle):
        parser.error("handle must contain 1–15 ASCII letters, digits, or underscores")
    if args.handle.lower() in RESERVED_ROUTES:
        parser.error(f"'{args.handle}' is a reserved X route; provide a profile handle")
    if args.max_scrolls < 0:
        parser.error("--max-scrolls must be non-negative")
    args.categories = list(dict.fromkeys(args.categories))
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        return asyncio.run(export_profile(args))
    except (Error, OSError) as error:
        LOG.error("Could not finish the export: %s", error)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
