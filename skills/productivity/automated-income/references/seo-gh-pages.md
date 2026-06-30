# SEO Optimization for GitHub Pages Store

Minimal SEO checklist for static GitHub Pages product stores.

## Meta Tags (required)

```html
<title>Store Name — Keyword Phrase</title>
<meta name="description" content="Compelling 150-char description with keywords">
<meta name="keywords" content="keyword1, keyword2, keyword3">
<meta name="robots" content="index, follow">
<link rel="canonical" href="https://USERNAME.github.io/REPO">
```

## Open Graph (for social sharing)

```html
<meta property="og:title" content="Store Name">
<meta property="og:description" content="Description">
<meta property="og:type" content="website">
<meta property="og:url" content="https://USERNAME.github.io/REPO">
<meta property="og:site_name" content="Site Name">
```

## Twitter Card

```html
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Store Name">
<meta name="twitter:description" content="Description">
```

## Structured Data (JSON-LD)

For software products, use `SoftwareApplication` schema:

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "name": "Product Name",
  "applicationCategory": "DeveloperApplication",
  "operatingSystem": "Linux, macOS, Windows",
  "offers": [
    {"@type": "Offer", "name": "Product A", "price": "9.00", "priceCurrency": "USD"}
  ],
  "author": {"@type": "Person", "name": "username", "url": "https://github.com/username"}
}
</script>
```

## robots.txt

```
User-agent: *
Allow: /
Sitemap: https://USERNAME.github.io/REPO/sitemap.xml
```

## sitemap.xml

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://USERNAME.github.io/REPO/</loc>
    <lastmod>2026-05-29</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
```

## Product Card Pattern

Each product card in the store should include:
- Product name + tag (Python Package / Shell Scripts / etc.)
- One-line description
- 3-4 bullet features
- Price + CTA button (PayPal link or pip install)
- Link to GitHub repo for free products