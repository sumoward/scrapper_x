import contextlib
import io
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, MagicMock, patch

from playwright.async_api import Error, async_playwright

from main import CDP_ENDPOINT, Post, export_profile, main, parse_args, save_posts, scrape_posts


class CliTests(unittest.TestCase):
    def test_handle_and_category_validation(self):
        args = parse_args(["@Example", "--categories", "replies", "replies", "posts"])
        self.assertEqual(args.handle, "Example")
        self.assertEqual(args.categories, ["replies", "posts"])
        for argv in (["https://x.com/example"], ["user", "--max-scrolls", "-1"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    parse_args(argv)
                self.assertEqual(raised.exception.code, 2)

    def test_rejects_reserved_routes_case_insensitively(self):
        for handle in (
            "@HoMe", "explore", "NOTIFICATIONS", "messages", "search", "settings",
            "@I", "compose", "login", "logout", "signup", "tos", "privacy", "jobs",
        ):
            stderr = io.StringIO()
            with self.subTest(handle=handle), contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as raised:
                    parse_args([handle])
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("is a reserved X route; provide a profile handle", stderr.getvalue())
        self.assertEqual(parse_args(["@HomeTeam"]).handle, "HomeTeam")

    def test_connection_failure_is_nonzero(self):
        with patch("main.export_profile", side_effect=Error("connection refused")):
            with self.assertLogs("main", level="ERROR") as logs:
                self.assertEqual(main(["Example"]), 1)
        self.assertIn("connection refused", logs.output[0])


class OutputTests(unittest.TestCase):
    def test_preserves_long_posts_with_equal_timestamps_and_writes_short_posts(self):
        timestamp = "2026-03-12T12:00:00.000Z"
        with TemporaryDirectory() as temp:
            output = Path(temp)
            save_posts(
                [Post(timestamp, "élan"), Post(timestamp, "a" * 281), Post(timestamp, "b" * 281)],
                "posts",
                output,
            )
            self.assertIn("élan", (output / "posts_short.txt").read_text(encoding="utf-8"))
            files = sorted((output / "posts_long").iterdir())
            self.assertEqual(len(files), 2)
            self.assertIn("a" * 281, files[0].read_text(encoding="utf-8"))
            self.assertIn("b" * 281, files[1].read_text(encoding="utf-8"))


class BrowserTests(unittest.IsolatedAsyncioTestCase):
    async def test_collects_cards_before_and_after_dom_replacement(self):
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                executable_path=os.environ.get("TEST_CHROMIUM_EXECUTABLE"),
            )
            try:
                page = await browser.new_page()
                await page.set_content(
                    """
                    <body style="height:2000px">
                    <section id="timeline"></section>
                    <script>
                    function card(id, text) {
                        return `<article data-testid="tweet">
                          <a href="https://x.com/example/status/${id}">
                            <time datetime="2026-03-12T12:00:00Z"></time>
                          </a><div data-testid="tweetText">${text}</div>
                        </article>`;
                    }
                    const timeline = document.querySelector('#timeline');
                    timeline.innerHTML = card(1, 'first') + card(1, 'duplicate') +
                        '<article data-testid="tweet"><time></time></article>';
                    window.addEventListener('scroll', () => {
                        timeline.innerHTML = card(2, 'second');
                    }, {once: true});
                    </script>
                    """
                )
                self.assertEqual([post.text for post in await scrape_posts(page, 1)], ["first", "second"])
            finally:
                await browser.close()


class ExportTests(unittest.IsolatedAsyncioTestCase):
    async def test_redirect_is_reported_but_other_tabs_are_saved(self):
        page = MagicMock()
        first_post = Post("2026-03-12T12:00:00Z", "example post")

        async def goto(url, **kwargs):
            page.url = "https://x.com/i/flow/login" if url.endswith("/likes") else url
            return None

        page.goto = AsyncMock(side_effect=goto)
        page.close = AsyncMock()
        context = MagicMock(new_page=AsyncMock(return_value=page))
        chromium = MagicMock(connect_over_cdp=AsyncMock(return_value=MagicMock(contexts=[context])))
        playwright = MagicMock()
        playwright.__aenter__ = AsyncMock(return_value=MagicMock(chromium=chromium))
        playwright.__aexit__ = AsyncMock(return_value=False)

        with TemporaryDirectory() as temp, patch("main.async_playwright", return_value=playwright):
            args = parse_args(["Example", "--categories", "likes", "posts", "--output", temp])
            with patch("main.scrape_posts", return_value=[first_post]) as scrape, self.assertLogs("main"):
                self.assertEqual(await export_profile(args), 1)
            scrape.assert_awaited_once_with(page, args.max_scrolls)
            output = list(Path(temp).glob("run-*/*"))
            self.assertEqual([path.name for path in output], ["posts_short.txt"])
            self.assertIn(first_post.text, output[0].read_text(encoding="utf-8"))
        chromium.connect_over_cdp.assert_awaited_once_with(CDP_ENDPOINT, timeout=15_000)
        page.close.assert_awaited_once()
