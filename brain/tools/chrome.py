"""Reads a page through your own Chrome, where you are already signed in."""

import subprocess

from langchain_core.tools import tool

from brain.tools.web import page_result

# Opens the link in a background tab, copies its visible text, and closes the
# tab. If the page is already open, it reads that tab and leaves it alone.
SCRIPT = """
on run argv
  set theLink to item 1 of argv
  set grab to "(document.querySelector('main') || document.body).innerText"
  tell application id "com.google.Chrome"
    repeat with w in windows
      if mode of w is "normal" then
        repeat with t in tabs of w
          if URL of t is theLink then return theLink & linefeed & (execute t javascript grab)
        end repeat
      end if
    end repeat

    set theWindow to missing value
    repeat with w in windows
      if mode of w is "normal" then
        set theWindow to w
        exit repeat
      end if
    end repeat
    if theWindow is missing value then set theWindow to make new window

    set oldTab to active tab index of theWindow
    set t to make new tab at end of tabs of theWindow with properties {URL:theLink}
    set active tab index of theWindow to oldTab
    try
      repeat 40 times
        delay 0.5
        if not (loading of t) then exit repeat
      end repeat
      delay 1.5
      set answer to (URL of t) & linefeed & (execute t javascript grab)
      close t
      return answer
    on error message number code
      close t
      error message number code
    end try
  end tell
end run
"""

SETTING = (
    "Chrome is blocking this. Tell the user to turn on, in Chrome's menu bar: "
    "View > Developer > Allow JavaScript from Apple Events."
)
PERMISSION = (
    "macOS is blocking this. Tell the user to allow Google Chrome under "
    "System Settings > Privacy & Security > Automation, for the app running Iniviv."
)


@tool
def read_in_chrome(url: str) -> str:
    """Read a web page through the user's own Chrome, where they are signed in.

    Use this when read_url could not read the page, when the page is private,
    or when the user says to use Chrome.

    Args:
        url: The link the user gave
    """
    if "://" not in url:
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        return "Only http and https links can be read."
    try:
        # the link is passed separately, so it can't run as part of the script
        result = subprocess.run(
            ["osascript", "-", url],
            input=SCRIPT,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return "Chrome took too long to answer."

    if result.returncode != 0:
        error = result.stderr.strip()
        if "JavaScript through AppleScript is turned off" in error:
            return SETTING
        if "-1743" in error:
            return PERMISSION
        return f"Chrome could not read it: {error}"

    final_url, _, text = result.stdout.partition("\n")
    if not text.strip() or text.strip() == "missing value":
        return f"{final_url} has no readable text."
    return page_result(final_url, text.strip())
