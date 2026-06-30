# GitHub File Upload Without Git Clone

When `git clone` is too slow or fails (slow network, large repos, limited disk),
use the GitHub Contents API to create/update files directly in a repo.

## Create a New File

```bash
export GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | cut -d= -f2 | tr -d '\n\r')
OWNER="ulnit"
REPO="my-fork"

# Base64-encode the file content
CONTENT=$(python3 -c "import base64,sys; print(base64.b64encode(sys.stdin.buffer.read()).decode())" < myfile.sh)

# Push to repo
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/$OWNER/$REPO/contents/myfile.sh" \
  -d "{
    \"message\": \"feat: add myfile\",
    \"content\": \"$CONTENT\",
    \"branch\": \"main\"
  }"
```

## Update an Existing File (requires SHA)

When updating an existing file, you must provide the file's current SHA:

```bash
# Step 1: Get the current file's SHA
FILE_SHA=$(curl -s \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/$OWNER/$REPO/contents/README.md" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['sha'])")

# Step 2: Upload new content with the SHA
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/$OWNER/$REPO/contents/README.md" \
  -d "{
    \"message\": \"docs: update README\",
    \"content\": \"$NEW_CONTENT\",
    \"branch\": \"main\",
    \"sha\": \"$FILE_SHA\"
  }"
```

## Pitfalls

- **SHA mismatch on consecutive writes**: After writing file A, the repo tree changes. File B's SHA from the initial listing is now stale. Re-fetch the SHA immediately before each update.
- **Use full SHAs**: The content API returns full 40-char SHAs. Don't truncate.
- **Fine-grained PAT limitation**: This technique works on the user's own repos/forks. Cross-repo uploads to upstream will fail with `403` if using a Fine-grained PAT scoped to the user's repos.