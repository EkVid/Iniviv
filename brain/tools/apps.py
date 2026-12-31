"""Tools that control apps on this Mac."""

import subprocess

from langchain_core.tools import tool


@tool
def open_app(name: str) -> str:
    """Open an app installed on the user's Mac.

    Use this when the user names an app, such as Visual Studio Code or Slack.
    For websites use open_url, and for YouTube use open_youtube.
    You can't see which apps are installed, so always call this to find out.

    Args:
        name: The app's name, e.g. Slack
    """
    if "/" in name:
        return "Give the app's name, not a path."

    result = subprocess.run(["open", "-a", name], capture_output=True, text=True)
    if result.returncode != 0:
        return f"Could not open {name}: {result.stderr.strip()}"
    return f"Opened {name}"
