#!/usr/bin/env python3
"""Bugcrowd API wrapper using session cookie auth.

Usage:
    export BC_SESSION="<jwt_from_browser>"
    export BC_CROWD="<session_key_from_browser>"
    python3 bc.py targets    # List best programs to hunt
    python3 bc.py all         # Full program listing
    python3 bc.py raw         # Flat reward/program dump
    python3 bc.py submit <slug>  # Create draft submission (reads bc_submit.json)
"""

import json, sys, os, re, html
from urllib.request import Request, urlopen
from urllib.parse import urlencode

SESSION = os.environ.get("BC_SESSION", "")
CROWD = os.environ.get("BC_CROWD", "")

class Bugcrowd:
    BASE = "https://bugcrowd.com"
    
    def __init__(self):
        self.cookie = f"_bugcrowd_session={SESSION}; _crowdcontrol_session_key={CROWD}"

    def _get(self, path: str) -> dict:
        req = Request(f"{self.BASE}{path}", headers={
            "Cookie": self.cookie,
            "Accept": "application/json"
        })
        return json.loads(urlopen(req, timeout=30).read())

    def _post(self, path: str, data: dict, csrf: str) -> dict:
        payload = json.dumps(data).encode()
        req = Request(f"{self.BASE}{path}", data=payload, headers={
            "Cookie": self.cookie,
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf,
            "Accept": "application/json"
        }, method="POST")
        return json.loads(urlopen(req, timeout=30).read())

    def engagements(self, page: int = 1, limit: int = 100) -> dict:
        """List all available engagements/programs."""
        params = urlencode({"page": page, "limit": limit, "sort": "promoted"})
        return self._get(f"/engagements.json?{params}")

    def get_form_csrf(self, slug: str) -> str:
        """Extract the submission form CSRF token from React props."""
        req = Request(f"{self.BASE}/engagements/{slug}/submissions/new", headers={
            "Cookie": self.cookie
        })
        content = urlopen(req, timeout=30).read().decode()
        for m in re.finditer(r'data-react-props=\"({.*?createUrl.*?})\"', content):
            props = html.unescape(m.group(1))
            try:
                return json.loads(props)['csrfToken']
            except: pass
        raise RuntimeError("Could not extract form CSRF token")

    def submit_draft(self, slug: str, title: str, target_id: str,
                     description: str, bug_url: str = "",
                     vrt_id: str = "") -> dict:
        """Create a draft submission. Returns dict with editUrl and message."""
        csrf = self.get_form_csrf(slug)
        payload = {
            "submission": {
                "title": title,
                "target_id": target_id,
                "bug_url": bug_url,
                "description": description,
            }
        }
        if vrt_id:
            payload["submission"]["original_vrt_id"] = vrt_id
        
        return self._post(f"/engagements/{slug}/submissions", payload, csrf)

    def find_targets(self, min_reward: int = 100, max_reward: int = 10000,
                     exclude_big: bool = True, limit: int = 20) -> list[dict]:
        """Find promising targets with scoring."""
        big_names = {"okta", "zendesk", "openai", "chime", "one trust", "verisign",
                     "cloudflare", "shopify", "uber", "airbnb", "google", "microsoft"}
        all_engagements = self.engagements(limit=200)
        progs = all_engagements.get("engagements", [])
        
        results = []
        for p in progs:
            name = p.get("name", "")
            brief = p.get("briefUrl", "")
            reward = p.get("rewardSummary", {})
            min_r = str(reward.get("minReward", ""))
            max_r = str(reward.get("maxReward", ""))
            industry = p.get("industryName", "")
            
            if exclude_big and name.lower() in big_names:
                continue
            if p.get("isDemo"):
                continue
            if p.get("accessStatus") != "open":
                continue
            
            score = 0
            if "Points" in min_r or "Points" in max_r:
                score += 5
            try:
                max_val = int(''.join(c for c in max_r if c.isdigit()))
                if max_val < 5000: score += 3
                elif max_val < 10000: score += 1
            except: pass
            if industry in {"Retail", "Hospitality", "Government", "Utilities"}:
                score += 2
            if any(k in name.lower() for k in ["latam", "brazil", "mexico"]):
                score += 3
            
            results.append({
                "name": name, "brief_url": brief,
                "reward": f'{min_r} - {max_r}',
                "industry": industry, "score": score,
                "tagline": p.get("tagline", "")[:80],
            })
        
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]


if __name__ == "__main__":
    if not SESSION:
        print("Set BC_SESSION and BC_CROWD env vars from browser DevTools cookies")
        sys.exit(1)
    
    bc = Bugcrowd()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "targets"
    
    if cmd == "all":
        data = bc.engagements(limit=200)
        print(json.dumps(data, indent=2, ensure_ascii=False)[:5000])
    elif cmd == "targets":
        targets = bc.find_targets()
        for t in targets:
            icon = "⭐" if t["score"] >= 8 else ("🔶" if t["score"] >= 5 else "  ")
            print(f'{icon} {t["name"]:<35s} {t["reward"]:<20s} {t["industry"]}')
    elif cmd == "raw":
        data = bc.engagements(limit=200)
        for p in data.get("engagements", []):
            r = p.get("rewardSummary", {})
            print(f'{p["name"]:40s} {r.get("minReward","?"):>6}-{r.get("maxReward","?"):<6} {p.get("industryName","")}')
    elif cmd == "submit":
        slug = sys.argv[2]
        # Read submission data from file
        with open("bc_submit.json") as f:
            sub = json.load(f)["submission"]
        result = bc.submit_draft(
            slug=slug,
            title=sub["title"],
            target_id=sub["target_id"],
            description=sub["description"],
            bug_url=sub.get("bug_url", ""),
            vrt_id=sub.get("vrt_id", sub.get("original_vrt_id", "")),
        )
        print(json.dumps(result, indent=2))