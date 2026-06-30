# Lemonsqueezy Product Setup

Lemonsqueezy is a Merchant of Record platform (handles tax compliance) — ideal for selling digital products.

## Account Setup

1. Register at https://app.lemonsqueezy.com/signup (may have hCaptcha — manual registration recommended)
2. Store subdomain: `{username}.lemonsqueezy.com`
3. Store activation requires: business details, identity verification, bank account (manual step)

## Adding Products via Dashboard

Navigate to https://app.lemonsqueezy.com/products → "New Product"

**Required fields:**
- **Name** — product name (50-60 chars for SEO)
- **Description** — 120-160 chars recommended
- **Pricing model** — Single payment, Subscription, Lead magnet (free), Pay what you want
- **Price** — numeric value (currency based on account country)

**Optional:**
- Media (product images)
- Files (digital downloads)
- Links
- Variants (multiple pricing tiers)
- Confirmation modal customization
- Email receipt customization

## Browser Automation Notes

- The login page is at `https://auth.lemonsqueezy.com/login` (redirects to app.lemonsqueezy.com)
- Dashboard URL: `https://app.lemonsqueezy.com/products`
- Store URL: `https://{username}.lemonsqueezy.com` (requires activation first)
- Checkout link: `https://{username}.lemonsqueezy.com/checkout`
- Products show as "Published" immediately in test mode
- Total product count lags behind actual product list (caching)

## Test Mode to Live

Products can be created and published in test mode without store activation. To accept real payments, complete Setup → "Activate your store":
1. Business details
2. Identity verification 
3. Bank account connection
4. Two-factor authentication (2FA)

## API Access

Lemonsqueezy has a REST API at `https://api.lemonsqueezy.com/v1/` but requires an API key generated from the dashboard (Settings → API), not email/password auth. The `v1/auth/login` endpoint does not exist — use dashboard API keys.

## Pricing Models

| Model | Use Case |
|-------|----------|
| Single payment | One-time purchase (Bug Bounty Kit) |
| Subscription | Recurring SaaS billing |
| Lead magnet | Free product (email capture) |
| Pay what you want | Customer-defined price |

## Pitfalls

- Currency defaults to account country (CN¥ for China-based accounts) — change in Settings
- Store activation is manual (requires real identity docs)
- API key generation is per-store, not per-user
- Product list "Total products" counter may show 0 even with published products (caching delay)