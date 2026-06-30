# Bugcrowd Submission Markdown Format

The Bugcrowd description editor has specific quirks. Use this format to avoid mangled rendering.

## Rules

1. **NO pipe tables.** The editor drops `|` separators, turning `| Column A | Column B |` into `Column AColumn B`.
   Use arrow-bullet lists instead:
   ```
   - Field → Value
   - Finding → Impact
   ```

2. **NO HTML tags.** Stray `<br>`, `</b>`, `<script>` tags from copy-paste persist in the editor and render literally.

3. **Use clean markdown.** Bold with `**bold**`, code blocks with triple backticks, bullets with `-`.

## Correct Format

```markdown
## Steps To Reproduce

### Finding 1: Example

```
curl -sk https://target.com/path
```

Response reveals:
- Item 1: value
- Item 2: value

## Impact

- Finding A → Impact description
- Finding B → Impact description

## Remediation

1. Step one
2. Step two
3. Step three
```

## Wrong Format (DO NOT USE)

```markdown
| Header A | Header B |
|----------|----------|
| Value A | Value B |
<br>
<b>Disclosure</b>...
```