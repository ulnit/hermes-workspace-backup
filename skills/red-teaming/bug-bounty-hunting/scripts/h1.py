#!/usr/bin/env python3
"""HackerOne API wrapper — authentication, programs, reports, scopes, submissions.

Usage as CLI:
    python3 h1.py programs [--bounties] [--open] [--search=keyword]
    python3 h1.py program <handle>              # show program details
    python3 h1.py scopes <handle>               # list structured scopes
    python3 h1.py reports                       # list my reports
    python3 h1.py submit <handle> <title> <vuln_info> [--severity=medium]
    python3 h1.py find-targets [--limit=30]     # scored/filtered target list
    python3 h1.py me                            # my hacker profile info

Usage as module:
    from h1 import HackerOne
    h1 = HackerOne()
    programs = h1.programs(offers_bounties=True, submission_state="open")
"""

import os
import json
import sys
import argparse
from pathlib import Path
from urllib.parse import urlencode
from typing import Optional

import requests


def _load_token() -> tuple[str, str]:
    """Load HackerOne API token from environment or .env file."""
    import re
    username = os.environ.get("H1_API_USERNAME", "sean_tjw_pi")
    token = os.environ.get("HACKERONE_API_TOKEN") or os.environ.get("H1_TOKEN")

    if token:
        return username, token

    env_paths = [Path.home() / ".hermes" / ".env", Path.home() / ".env"]
    for env_path in env_paths:
        if env_path.exists():
            content = env_path.read_text()
            # Use regex for reliable token extraction (handles base64 tokens with = suffix)
            m = re.search(r'HACKERONE_API_TOKEN=(.+)', content)
            if m:
                token = m.group(1).strip()
                return username, token

    raise RuntimeError(
        "HACKERONE_API_TOKEN not found. Set in ~/.hermes/.env or export it."
    )


class HackerOne:
    """HackerOne API client with HTTP Basic Auth."""

    BASE = "https://api.hackerone.com/v1"

    def __init__(self, username: str | None = None, token: str | None = None):
        self.username = username or os.environ.get("H1_API_USERNAME", "sean_tjw_pi")
        self.token = token or os.environ.get("HACKERONE_API_TOKEN", "")
        if not self.token:
            self.username, self.token = _load_token()
        self.session = requests.Session()
        self.session.auth = (self.username, self.token)
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "h1-pi-scanner/1.0",
        })

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = self.session.get(f"{self.BASE}{path}", params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, data: dict) -> dict:
        resp = self.session.post(f"{self.BASE}{path}", json=data, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _paginate(self, path: str, params: dict | None = None, max_pages: int = 20) -> list[dict]:
        all_data = []
        for page in range(1, max_pages + 1):
            p = dict(params or {})
            p["page[number]"] = page
            p["page[size]"] = 100
            result = self._get(path, p)
            items = result.get("data", [])
            all_data.extend(items)
            if not items or not result.get("links", {}).get("next"):
                break
        return all_data

    def programs(self, offers_bounties=None, submission_state=None, search=None,
                 page=1, page_size=100) -> dict:
        params = {"page[number]": page, "page[size]": page_size}
        filters = {}
        if offers_bounties is not None:
            filters["offers_bounties"] = str(offers_bounties).lower()
        if submission_state:
            filters["submission_state"] = submission_state
        if search:
            filters["search"] = search
        for k, v in filters.items():
            params[f"filter[{k}]"] = v
        return self._get("/hackers/programs", params)

    def all_programs(self, **filters) -> list[dict]:
        return self._paginate("/hackers/programs", {
            f"filter[{k}]": str(v).lower() for k, v in filters.items() if v is not None
        })

    def program(self, handle: str) -> dict:
        return self._get(f"/hackers/programs/{handle}")

    def structured_scopes(self, handle: str) -> list[dict]:
        return self._paginate(f"/hackers/programs/{handle}/structured_scopes")

    def my_reports(self, page: int = 1) -> dict:
        return self._get("/hackers/me/reports", {"page[number]": page})

    def create_report(self, program_handle: str, title: str,
                      vulnerability_information: str, severity: str = "medium",
                      impact: str = "", weakness_id: str | None = None) -> dict:
        """Submit a report. Requires WRITE-permission token (read-only tokens get 401).
        Uses POST /v1/reports?team_handle=X, not /v1/hackers/reports."""
        attrs = {"title": title, "vulnerability_information": vulnerability_information,
                 "severity_rating": severity}
        if impact:
            attrs["impact"] = impact
        if weakness_id:
            attrs["weakness_id"] = weakness_id
        url = f"{self.BASE}/v1/reports?team_handle={program_handle}"
        resp = self.session.post(url, json={"data": {"type": "report", "attributes": attrs}}, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def profile(self) -> dict:
        return self._get("/hackers/me")

    def find_targets(self, min_bounty: bool = True, open_submission: bool = True,
                     exclude_big: bool = True, limit: int = 30) -> list[dict]:
        big_handles = {"cloudflare", "linkedin", "twitter", "facebook", "google",
                       "airbnb", "uber", "microsoft", "apple", "amazon", "github",
                       "gitlab", "shopify", "dropbox", "slack", "paypal", "stripe",
                       "netflix", "spotify", "atlassian", "adobe", "oracle", "ibm",
                       "intel", "dell", "cisco", "vmware", "redhat", "salesforce",
                       "servicenow", "wordpress", "drupal", "security"}
        programs = self.all_programs(
            offers_bounties=min_bounty,
            submission_state="open" if open_submission else None)
        results = []
        for p in programs[:limit * 3]:
            attrs = p.get("attributes", {})
            handle = attrs.get("handle", "")
            if exclude_big and handle.lower() in big_handles:
                continue
            if attrs.get("state") == "paused":
                continue
            score = 0
            if attrs.get("offers_bounties"):
                score += 3
            if attrs.get("submission_state") == "open":
                score += 2
            if attrs.get("triage_active"):
                score += 1
            if attrs.get("number_of_reports_for_user", 0) < 50:
                score += 1
            results.append({
                "handle": handle, "name": attrs.get("name"),
                "bounties": attrs.get("offers_bounties"),
                "submission": attrs.get("submission_state"),
                "triage": attrs.get("triage_active"),
                "score": score,
            })
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]


def main():
    parser = argparse.ArgumentParser(description="HackerOne API CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_progs = sub.add_parser("programs", help="List public programs")
    p_progs.add_argument("--bounties", action="store_true")
    p_progs.add_argument("--open", action="store_true")
    p_progs.add_argument("--search")
    p_progs.add_argument("--all", action="store_true")

    p_prog = sub.add_parser("program", help="Show program details")
    p_prog.add_argument("handle")

    p_scopes = sub.add_parser("scopes", help="List program scopes")
    p_scopes.add_argument("handle")

    sub.add_parser("reports", help="List my reports")

    p_submit = sub.add_parser("submit", help="Submit a report")
    p_submit.add_argument("handle")
    p_submit.add_argument("title")
    p_submit.add_argument("vuln_info")
    p_submit.add_argument("--severity", default="medium",
                          choices=["low", "medium", "high", "critical"])
    p_submit.add_argument("--cwe")

    p_find = sub.add_parser("find-targets", help="Find good bounty targets")
    p_find.add_argument("--include-big", action="store_true")
    p_find.add_argument("--limit", type=int, default=30)

    sub.add_parser("me", help="My hacker profile")

    args = parser.parse_args()
    h1 = HackerOne()

    try:
        if args.command == "programs":
            if args.all:
                data = h1.all_programs(
                    offers_bounties=True if args.bounties else None,
                    submission_state="open" if args.open else None)
                result = {"data": data, "total": len(data)}
            else:
                result = h1.programs(
                    offers_bounties=True if args.bounties else None,
                    submission_state="open" if args.open else None,
                    search=args.search)
        elif args.command == "program":
            result = h1.program(args.handle)
        elif args.command == "scopes":
            result = h1.structured_scopes(args.handle)
        elif args.command == "reports":
            result = h1.my_reports()
        elif args.command == "submit":
            result = h1.create_report(args.handle, args.title, args.vuln_info,
                                      severity=args.severity, weakness_id=args.cwe)
        elif args.command == "find-targets":
            result = h1.find_targets(exclude_big=not args.include_big, limit=args.limit)
        elif args.command == "me":
            result = h1.profile()
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except requests.HTTPError as e:
        print(f"Error: {e}", file=sys.stderr)
        if e.response is not None:
            print(e.response.text, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()