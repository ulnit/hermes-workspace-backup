# Chinese Platform Traffic Channels (from Pi, June 2026)

Tested from Raspberry Pi (arm64, Debian, China network).

## Accessible (can automate or attempt browser login)
| Platform | URL | Type | Registration | Traffic Potential |
|----------|-----|------|-------------|-------------------|
| 掘金 | juejin.cn | Dev community | 手机号/微信 | VERY HIGH — #1 CN dev platform |
| Gitee | gitee.com | Git hosting | 手机号 | HIGH — 10M+ CN developers |
| 简书 | jianshu.com | Writing platform | Email/phone | MEDIUM — long-form content |
| ShowwCase | showwcase.com | Dev showcase | Email | LOW — small but growing |

## Blocked on Pi (need manual browser from user's machine)
| Platform | Blocker | Workaround |
|----------|---------|------------|
| 掘金 | SPA slow on Pi browser | User registers in their browser, agent uses API |
| Gitee | Phone verification | User registers in their browser, agent mirrors repos |
| CSDN | HTTP 521 | May be intermittent |
| SegmentFault | HTTP 410 | May need different URL |

## Bing SEO Strategy
Bing is the only major search engine accessible from China without VPN:
- Submit URLs via IndexNow: `GET https://www.bing.com/indexnow?url=<url>&key=<key>`
- Add Chinese keywords to GitHub repo descriptions for better Bing ranking
- `site:github.com/ulnit` shows indexed repos on Bing

## Key Insight
Chinese platforms (掘金, Gitee) have the highest traffic potential but require phone verification for registration. The user needs to register once manually, then the agent can automate content publishing. This is the fastest path to breaking the zero-traffic deadlock.