"""Update the public GitHub statistics in the profile SVG."""
import json
import os
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

PROFILE = Path(__file__).resolve().parents[1] / "assets/profile.svg"
TEMPLATE = PROFILE.with_name("profile.template.svg")
QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: [OWNER], privacy: PUBLIC) {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""


def fetch_stats():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": "Vancelos"}}).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
            "User-Agent": "Vancelos-profile",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    user = result["data"]["user"]
    return (
        user["repositories"]["totalCount"],
        user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
    )


def replace_value(svg, index, value):
    pattern = rf'(<text id="value{index}"[^>]*>).*?(</text>)'
    svg, count = re.subn(pattern, lambda m: m[1] + f"{value:,}" + m[2], svg)
    if count != 1:
        raise ValueError(f"Missing or duplicate text field {index}")
    return svg


def update_svg(svg, repositories, contributions):
    svg = replace_value(svg, 11, repositories)
    svg = replace_value(svg, 13, contributions)
    ET.fromstring(svg)
    return svg


if __name__ == "__main__":
    PROFILE.write_text(update_svg(TEMPLATE.read_text(), *fetch_stats()))
