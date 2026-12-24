#!/usr/bin/env python3
"""The dco check for the Scullery ingredient catalogue.

Outside contributors sign off every commit under the Developer Certificate
of Origin 1.1 with a Signed-off-by line that matches the commit's author.
Work by Bristlecone IT Services, LLC's own accounts carries no sign-off,
because the company publishes it itself under the same CC0 1.0 and MIT
terms (CONTRIBUTING.md, "Sign-Off").

A pull request is exempt only by authenticated GitHub account: the account
that opened it must be a company account in .github/dco-accounts.json, and
every commit's author account must be a company account or a tool account
listed there. Accounts match by ID, never by a commit's name or email. Any
other pull request needs a matching sign-off on every commit, even one that
claims a maintainer's name or address. Merge commits are skipped.

Usage (from the dco workflow, with GITHUB_TOKEN set):
    python3 tools/dco_check.py --repo OWNER/NAME --pr NUMBER --opener-id ID

Exit status: 1 when a commit needs a sign-off it lacks, 0 otherwise.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request

ACCOUNTS_FILE = os.path.join(
    os.path.dirname(__file__), "..", ".github", "dco-accounts.json"
)

SIGN_OFF = re.compile(r"^Signed-off-by:[ \t]*(.+?)[ \t]*<([^<>\s]+)>[ \t]*$", re.M)


def load_accounts(path: str = ACCOUNTS_FILE) -> tuple[set[int], set[int]]:
    """Returns the company account IDs and the tool account IDs."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    company = {int(a["id"]) for a in data.get("company", [])}
    tools = {int(a["id"]) for a in data.get("tools", [])}
    return company, tools


def author_id(commit: dict):
    """The GitHub account GitHub linked to the commit's author, or None."""
    author = commit.get("author") or {}
    value = author.get("id")
    return int(value) if value is not None else None


def is_merge(commit: dict) -> bool:
    return len(commit.get("parents") or []) > 1


def has_matching_sign_off(commit: dict) -> bool:
    """True when a Signed-off-by line names the commit author's name and email."""
    git = commit.get("commit") or {}
    author = git.get("author") or {}
    name = (author.get("name") or "").strip().casefold()
    email = (author.get("email") or "").strip().casefold()
    if not name or not email:
        return False
    for signed_name, signed_email in SIGN_OFF.findall(git.get("message") or ""):
        if signed_name.strip().casefold() == name and signed_email.casefold() == email:
            return True
    return False


def judge(opener_id, commits: list, company: set, tools: set):
    """Returns (exempt, failures), where failures lists (sha, reason)."""
    checked = [c for c in commits if not is_merge(c)]
    allowed_authors = company | tools
    exempt = opener_id in company and all(
        author_id(c) in allowed_authors for c in checked
    )
    if exempt:
        return True, []
    failures = []
    for c in checked:
        if not has_matching_sign_off(c):
            failures.append(
                (c.get("sha", "?"), "no Signed-off-by line matching the commit's author")
            )
    return False, failures


def fetch_commits(repo: str, pr: int, token: str) -> list:
    """Every commit of the pull request, following the API's pages."""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr}/commits?per_page=100"
    commits = []
    while url:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            commits.extend(json.load(response))
            url = next_page(response.headers.get("Link", ""))
    return commits


def next_page(link_header: str):
    for part in link_header.split(","):
        match = re.search(r'<([^>]+)>;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--opener-id", type=int, required=True)
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("error: GITHUB_TOKEN is not set", file=sys.stderr)
        return 1

    company, tools = load_accounts()
    commits = fetch_commits(args.repo, args.pr, token)
    exempt, failures = judge(args.opener_id, commits, company, tools)

    if exempt:
        print("Opened and written by the company's own accounts; no sign-off needed.")
        return 0
    if not failures:
        print(f"All {len(commits)} commit(s) are signed off.")
        return 0
    for sha, reason in failures:
        print(f"::error title=Sign-off missing::Commit {sha[:12]}: {reason}.")
    print(
        "\nEvery commit needs a line like\n"
        "    Signed-off-by: Your Name <the address on the commit>\n"
        "certifying the Developer Certificate of Origin 1.1 "
        "(https://developercertificate.org). To add it to every commit on "
        "your branch, run\n"
        "    git rebase --signoff origin/main\n"
        "and push with --force-with-lease."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
