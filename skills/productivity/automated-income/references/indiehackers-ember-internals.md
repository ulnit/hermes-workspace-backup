# Indie Hackers — Ember.js Internals (May 2026)

## App fingerprint

- Module prefix: `indie-hackers`
- Version: `0.0.0+acea6f59`
- Ember: modern Octane+ (no `__container__` on DOM elements)
- Backend: Firebase Realtime Database (`indie-hackers.firebaseio.com`)
- Auth: Firebase Auth (`indie-hackers.firebaseapp.com`)
- Namespace index: `window.Ember.Namespace.NAMESPACES[1]` (NS0 is Ember Data `DS`)

## App instance access

```javascript
const Ember = window.Ember;
const appInstance = Ember.Namespace.NAMESPACES[1].__deprecatedInstance__;
```

Key lookups:
- `appInstance.lookup('service:store')` — Ember Data Store
- `appInstance.lookup('service:session')` — Session (but `currentUser` is null; use Store instead)
- `appInstance.lookup('router:main')` — Router

## Product model

Path: `products/<firebasePushId>`

Attributes (snapshot from May 2026):
```
approvedAt, avatarUrl, city, country, createdAt, deletedAt, description,
endDateStr, facebookUrl, following, googleAnalyticsAccount,
isUnclaimedPlaceholder, last30DaysRevenue, last30DaysUniques,
monthlyPageviews, monthlyRevenue, monthlySessions, monthlyUniques,
name, numFollowers, publishedAt, region, selfReportedMonthlyRevenue,
selfReportedRevenueAt, startDateStr, stripeAccount, tagIds, tagline,
twitterHandle, updatedAt, userRoles, websiteUrl
```

No explicit Ember Data relationships defined. `userRoles` is an array attribute (not a relationship).

## Firebase data shape

```json
{
  "createdTimestamp": 1780070589079,
  "description": "25 ready-to-use Python tools...",
  "isUnclaimedPlaceholder": false,
  "name": "AI Agent Toolkit",
  "selfReportedMonthlyRevenue": 0,
  "tagline": "Python automation tools for devs",
  "updatedTimestamp": 1780070589079,
  "userRoles": {
    "5USEj3cY4MMWcQ6Rs89IBCDHZpb2": {
      "createdTimestamp": 1780070589079,
      "role": "maker",
      "updatedTimestamp": 1780070589079
    }
  },
  "websiteUrl": "https://github.com/ulnit/ai-agent-toolkit"
}
```

Note: Firebase stores timestamps as epoch millis. The Ember serializer converts `userRoles` from an array (in JS) to an object keyed by userId (in Firebase).

## Product creation serialization

The serializer calls `_serializeUserRoles` during `.save()`. If `userRoles` is undefined, it throws:
```
TypeError: Cannot read properties of undefined (reading 'forEach')
    at e._serializeUserRoles
```

Must set `userRoles` as an array: `[{userId: '...', role: 'maker'}]`.

## Route structure

Key routes (from router recognizer):
- `new-product` — official product creation page
- `product.index` — product detail page
- `product.edit` — product editing
- `user.index` — user profile (crashes on new accounts)
- `user.settings`, `user.edit`, `user.options` — user management
- `products.index` — products database listing
- `products.new`, `products.submit` — product submission

## URL patterns

- Product: `https://www.indiehackers.com/product/<firebasePushId>`
- User: `https://www.indiehackers.com/<username>`
- Products DB: `https://www.indiehackers.com/products`
- Sign in: `https://www.indiehackers.com/sign-in`

## Firebase config

```json
{
  "apiKey": "AIzaSyB6rUw_KY1UObdN61ni2YbdBG-M45nX7bQ",
  "authDomain": "indie-hackers.firebaseapp.com",
  "databaseURL": "https://indie-hackers.firebaseio.com",
  "projectId": "indie-hackers",
  "storageBucket": "indie-hackers.appspot.com"
}
```

## Known issues (May 2026)

1. New accounts: `user.index` route crashes with `TypeError: Cannot read properties of null (reading 'uuid')` in `detectBrowserNav`
2. `userProducts/<uid>` and `usernames/<name>` paths are RTDB permission-denied for client reads
3. Direct URL navigation to SPA routes often returns empty pages — must navigate via homepage + Ember router