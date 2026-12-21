#!/usr/bin/env python3
"""Record the Criterion D product video from the running Candidate Matcher.

The recording shows the same checks as Test evidence and Observed Results,
plus the other main dashboard actions. Short English captions are drawn on
the page. No code and no face are shown.
"""

from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT / "sample_cvs"
BAD_DIR = SAMPLE_DIR / "bad_files"
VIDEO_DIR = Path("/tmp/ia_video_raw")
BASE_URL = "http://127.0.0.1:5000"

KEYWORDS = ["Python", "Flask", "SQL", "Communication", "Teamwork"]


def caption(page: Page, text: str, pause_ms: int = 3600) -> None:
    page.evaluate(
        """(text) => {
            let bar = document.getElementById("ia-caption");
            if (!bar) {
                bar = document.createElement("div");
                bar.id = "ia-caption";
                document.body.appendChild(bar);
            }
            bar.textContent = text;
            bar.style.cssText = [
                "position:fixed",
                "left:0",
                "right:0",
                "bottom:0",
                "background:rgba(0,0,0,0.82)",
                "color:#fff",
                "font:18px Arial, sans-serif",
                "padding:12px 18px",
                "z-index:99999",
                "line-height:1.35",
            ].join(";");
            document.body.style.paddingBottom = "96px";
        }""",
        text,
    )
    page.wait_for_timeout(pause_ms)


def show_message(page: Page) -> None:
    message = page.locator("p.message")
    if message.count() > 0:
        message.first.scroll_into_view_if_needed()


def login(page: Page, email: str, password: str) -> None:
    page.fill('input[name="email"]', "")
    page.fill('input[name="password"]', "")
    if email:
        page.type('input[name="email"]', email, delay=35)
    if password:
        page.type('input[name="password"]', password, delay=35)
    page.click('button:has-text("Login")')
    page.wait_for_load_state("networkidle")


def add_keyword(page: Page, word: str) -> None:
    field = page.locator('form[action$="/add_keyword"] input[name="keyword"]')
    field.scroll_into_view_if_needed()
    field.fill("")
    if word:
        field.type(word, delay=40)
    page.locator('form[action$="/add_keyword"] button:has-text("Add keyword")').click()
    page.wait_for_load_state("networkidle")


def upload_files(page: Page, paths: list[Path]) -> None:
    page.locator('input[name="files"]').scroll_into_view_if_needed()
    page.set_input_files('input[name="files"]', [str(path) for path in paths])
    page.wait_for_timeout(700)
    page.click('button:has-text("Upload")')
    page.wait_for_load_state("networkidle")


def run_scenario(page: Page) -> None:
    page.goto(f"{BASE_URL}/login", wait_until="networkidle")
    caption(page, "Candidate Matcher. This video shows normal, invalid and extreme tests.", 3200)

    caption(page, "T-03 invalid data. Login with empty email and password.", 1800)
    page.click('button:has-text("Login")')
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The program shows: Please enter both email and password.", 3000)

    caption(page, "T-02 invalid data. Login with the wrong password wrong123.", 1600)
    login(page, "hr@gmail.com", "wrong123")
    show_message(page)
    caption(page, "The program shows: Invalid email or password.", 3000)

    caption(page, "T-01 normal data. Login with hr@gmail.com and the correct password.", 1600)
    login(page, "hr@gmail.com", "hr12345")
    caption(page, "Login worked. The Dashboard is open.", 2600)

    caption(page, "T-12 invalid data. Click Process before any candidate is uploaded.", 1800)
    page.locator('button:has-text("Process")').scroll_into_view_if_needed()
    page.click('button:has-text("Process")')
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The program shows: No candidates to process.", 3000)

    caption(page, "T-06 invalid data. Click Upload with no file selected.", 1600)
    page.locator('button:has-text("Upload")').scroll_into_view_if_needed()
    page.click('button:has-text("Upload")')
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The program shows: No file selected.", 2800)

    caption(page, "T-05 invalid data. Try to upload resume.pdf.", 1600)
    upload_files(page, [BAD_DIR / "resume.pdf"])
    show_message(page)
    caption(page, "The PDF is rejected. Only .txt files are allowed.", 3000)

    caption(page, "Invalid data. Try to upload an empty file, empty.txt.", 1600)
    upload_files(page, [BAD_DIR / "empty.txt"])
    show_message(page)
    caption(page, "The empty file is rejected and is not stored.", 2800)

    caption(page, "T-04 normal data. Upload 01_Karolina_Nowak.txt.", 1600)
    upload_files(page, [SAMPLE_DIR / "01_Karolina_Nowak.txt"])
    page.get_by_text("Karolina Nowak").first.scroll_into_view_if_needed()
    caption(page, "The file is accepted. Karolina Nowak appears on the Dashboard.", 3000)

    caption(page, "T-12c invalid data. Click Process with a candidate but no keywords.", 1800)
    page.locator('button:has-text("Process")').scroll_into_view_if_needed()
    page.click('button:has-text("Process")')
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The program shows: No keywords to match.", 2800)

    caption(page, "T-08b invalid data. Try to add an empty keyword.", 1600)
    add_keyword(page, "")
    show_message(page)
    caption(page, "The program shows: Keyword cannot be empty.", 2600)

    caption(page, "T-08 normal data. Add the keyword Python.", 1400)
    add_keyword(page, "Python")
    show_message(page)
    caption(page, "Python appears in the keyword list.", 2400)

    caption(page, "T-09b invalid data. Try to add python again.", 1500)
    add_keyword(page, "python")
    show_message(page)
    caption(page, "The program shows that the keyword is already in the list.", 2800)

    for word in ["Flask", "SQL", "Communication", "Teamwork"]:
        caption(page, f"Normal data. Add the keyword {word}.", 900)
        add_keyword(page, word)
    caption(page, "Five job keywords are now in the list. This is the maximum.", 2600)

    caption(page, "Extreme data. Try to add a sixth keyword, Excel.", 1500)
    add_keyword(page, "Excel")
    show_message(page)
    caption(page, "The sixth keyword is rejected. Only five keywords are allowed.", 3000)

    caption(page, "Main feature. Edit Teamwork, then save it back as Teamwork.", 1400)
    teamwork_row = page.locator("tr").filter(has=page.locator('input[name="keyword"][value="Teamwork"]'))
    teamwork = teamwork_row.locator('input[name="keyword"]')
    teamwork.scroll_into_view_if_needed()
    teamwork.fill("")
    teamwork.type("Teamwork", delay=30)
    teamwork_row.locator('button:has-text("Save")').click()
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The keyword was saved.", 2200)

    caption(page, "Main feature. Delete Teamwork, then add it back.", 1400)
    teamwork_row = page.locator("tr").filter(has=page.locator('input[name="keyword"][value="Teamwork"]'))
    teamwork_row.locator('button:has-text("Delete")').click()
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "Teamwork was deleted.", 2000)
    add_keyword(page, "Teamwork")
    caption(page, "Teamwork is back. The job again has five keywords.", 2400)

    twelve = sorted(SAMPLE_DIR.glob("*.txt"))
    caption(page, "T-07 extreme data. Upload 12 .txt files in one selection.", 1800)
    upload_files(page, twelve)
    show_message(page)
    page.get_by_role("heading", name="Not scored yet").scroll_into_view_if_needed()
    caption(page, "12 candidates are on the Dashboard after one upload of 12 files.", 3600)
    page.get_by_text("Sofia Rossi").first.scroll_into_view_if_needed()
    caption(page, "The last uploaded candidate, Sofia Rossi, is also on the list.", 3200)

    caption(page, "T-11, T-13, T-14 and T-15. Click Process to score and rank candidates.", 1800)
    page.locator('button:has-text("Process")').scroll_into_view_if_needed()
    page.click('button:has-text("Process")')
    page.wait_for_load_state("networkidle")
    show_message(page)
    page.get_by_text("Leaderboard").scroll_into_view_if_needed()
    caption(page, "Each candidate has a match score. Scores go from highest to lowest.", 3000)
    caption(page, "The first three rows are highlighted in green.", 2800)
    sofia = page.get_by_text("Sofia Rossi")
    if sofia.count() > 0:
        sofia.first.scroll_into_view_if_needed()
        caption(page, "Extreme result. Sofia Rossi has a match score of 0.", 3000)
    page.get_by_text("Leaderboard").scroll_into_view_if_needed()
    caption(page, "The numbered leaderboard shows all 12 candidates.", 2800)

    caption(page, "Main feature. Remove one candidate from the list.", 1400)
    page.locator('form[action$="/remove_candidate"] button:has-text("Remove")').last.click()
    page.wait_for_load_state("networkidle")
    show_message(page)
    caption(page, "The candidate was removed.", 2400)

    caption(page, "Main feature. Log out.", 1400)
    page.click('a:has-text("Logout")')
    page.wait_for_load_state("networkidle")
    caption(page, "Logout worked. The login page is shown again.", 2800)
    caption(page, "End of testing. Invalid and extreme data were handled with clear messages.", 3200)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()

    if VIDEO_DIR.exists():
        shutil.rmtree(VIDEO_DIR)
    VIDEO_DIR.mkdir(parents=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not args.headed)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1280, "height": 900},
        )
        page = context.new_page()
        started = time.time()
        run_scenario(page)
        elapsed = time.time() - started
        context.close()
        browser.close()

    videos = list(VIDEO_DIR.glob("*.webm"))
    if not videos:
        raise SystemExit("No video was recorded.")
    print(videos[0])
    print(f"scenario_seconds={elapsed:.1f}")


if __name__ == "__main__":
    main()
