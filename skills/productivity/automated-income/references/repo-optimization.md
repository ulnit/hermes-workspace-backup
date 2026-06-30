# GitHub Repo Batch Optimization

**Purpose**: When you have 10+ product repos, optimize them all at once: descriptions, topics, FUNDING.yml, cross-links. This is a repeatable maintenance workflow that improves GitHub search ranking and social proof.

## Trigger

Use when:
- New products added and older repos have stale descriptions
- GitHub profile needs social proof (FUNDING.yml, Sponsor button)
- Search discoverability is low (missing topics/tags)
- Cross-linking between product repos is needed

## Steps

### 1. Update Repo Description (SEO)

```bash
TK=$(cat /tmp/ghtoken)
curl -s -u "ulnit:$TK" -X PATCH "https://api.github.com/repos/ulnit/REPO_NAME" \
  -d '{"description":"emoji Name — One-line pitch. Key features. Price."}'
```

**Format**: `emoji Name — description with keywords. features. $price.`

### 2. Add Topics (GitHub Search Tags)

```bash
curl -s -u "ulnit:$TK" -X PUT \
  "https://api.github.com/repos/ulnit/REPO_NAME/topics" \
  -H "Accept: application/vnd.github.mercy-preview+json" \
  -d '{"names":["keyword1","keyword2","keyword3","keyword4","keyword5"]}'
```

Max 5 topics. Choose high-search-volume keywords relevant to the product.

### 3. Add FUNDING.yml (Sponsor Button)

Create `.github/FUNDING.yml` in each repo:

```yaml
github: [ulnit]
custom: ["https://paypal.me/ulnit"]
```

This shows a "Sponsor" button on the repo page. Push via git or API.

### 4. Cross-Link Product READMEs

Add a "Related Products" section at the bottom of each README:

```markdown
---

## 🔗 Related Products

| Product | Description | Price |
|---------|-------------|-------|
| [Name](https://github.com/ulnit/repo) | One-line desc | $X |

> 🏪 [View All Products →](https://ulnit.github.io/agent-store)
```

Link to 2-6 related products. Group by category (agents → tools, data → API, etc.).

### 5. Batch Script Pattern

For updating all repos at once:

```bash
#!/bin/bash
TK=$(cat /tmp/ghtoken)

for repo in repo1 repo2 repo3; do
  curl -s -u "ulnit:$TK" -X PATCH "https://api.github.com/repos/ulnit/$repo" \
    -d "{\"description\":\"...\"}" > /dev/null

  curl -s -u "ulnit:$TK" -X PUT "https://api.github.com/repos/ulnit/$repo/topics" \
    -H "Accept: application/vnd.github.mercy-preview+json" \
    -d '{"names":["tag1","tag2","tag3","tag4","tag5"]}' > /dev/null

  mkdir -p ~/products/$repo/.github
  echo -e "github: [ulnit]\ncustom: [\"https://paypal.me/ulnit\"]" > ~/products/$repo/.github/FUNDING.yml

  cd ~/products/$repo
  if ! grep -q "Related Products" README.md; then
    echo -e "\n---\n\n## 🔗 Related Products\n..." >> README.md
  fi

  git add -A && git commit -m "🔄 Optimization" && git push
done
```

## Pitfalls

- **Token extraction**: Use `TK=$(cat /tmp/ghtoken)` — do NOT nest `$()` inside `$()`. Shell eval in terminal tool mangles nested subshells.
- **Token masking in execute_code**: The `curl -u` shell approach fails when the token is masked. Use `execute_code` with `urllib.request` + string concatenation auth header instead (see `references/github-storefront-pitfalls.md` for the pattern).
- **Topics API**: Requires `Accept: application/vnd.github.mercy-preview+json` header (preview API).
- **Local dirs vs repos**: Some products have different local directory names than GitHub repo names. Check with `ls ~/products/` before running batch scripts.
- **Push failures**: If `git push` fails with "no tracking upstream", use `git push origin master` (or `main`) explicitly.
- **Rate limiting**: GitHub API allows ~5000 requests/hour. Batch scripts with 15+ repos stay well within limits.
- **Empty commits**: Use `git diff --cached --quiet && git diff --quiet` to skip repos with no changes.
- **Bing IndexNow rate limit**: Only first 2-3 submissions get HTTP 202 per batch. Subsequent submissions return 403. Submit in small batches with delays, or prioritize GitHub Pages URLs over repo URLs.