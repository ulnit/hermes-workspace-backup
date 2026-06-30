# Bugcrowd Program URLs & Registration Feasibility

Last updated: May 2026. Based on `/engagements.json` (cookie auth) + per-target curl testing.
The API now returns only 24 programs with truncated data — `brief_url: ""`, `scope_rank: 99`, empty `state`/`rewards` for all entries.

## Full Program List with Accessibility & IDOR Notes

| # | Program | 域名 | 可访问 | 有注册 | IDOR潜力 | 备注 |
|---|---------|------|--------|--------|----------|------|
| 1 | Rapyd | rapyd.net | ? | ? | ? | Fintech API |
| 2 | Safety (OpenAI) | openai.com | ? | ? | ? |  |
| 3 | eToro | etoro.com | 🔴 CF 403 | ❌ | ❌ | CF JS Challenge + browser也block |
| 4 | Optus | optus.com.au | 🔴 geoblock | ❌ | ❌ | Australia-only, VPN无效 |
| 5 | Moovit | moovit.com | ? | ? | ? | 交通App |
| 6 | Fireblocks | fireblocks.com | 🔴 geoblock | ❌ | ❌ | Fintech，VPN也超时 |
| 7 | Luno | luno.com | ? | ? | ? | 加密交易所 |
| 8 | **Web.com** | bluehost.com, hostgator.com, networksolutions.com | 🔴 CF challenge | ❌ | ❌ | Cloudflare JS Challenge + CF Error 1009 browser |
| 9 | HostGator LATAM | hostgator.com.br, hostgator.com.mx | 🔴 CF 403 | ❌ | ❌ | 所有子域CF JS Challenge |
| 10 | Blockchain.com | blockchain.com | 🔴 CF 403 | ❌ | ❌ | CF block |
| 11 | Magic Labs | magic.link | 🟡 301 (no CF block) | ❌ | ❌ | 全部端点需auth token，api.magic.link→403 |
| 12 | Chime | chime.com | 🔴 CF 403 | ❌ | ❌ | 银行 |
| 13 | Zendesk | zendesk.com | 🔴 CF 403 | ❌ | ❌ | www返回403，大部分子域重定向到help-center-closed。仅developer/support/help可访问 |
| 14 | Okta | okta.com | 🟢 200 (CF proxy, not blocking) | ? | ? | 身份平台 |
| 15 | OneTrust | onetrust.com | 🔴 OAuth 401 | ❌ | ❌ | 全部端点401+OAuth |
| 16 | SnapNames | snapnames.com | 🔴 CF 403 | ❌ | ❌ | Cloudflare blocked |
| 17 | BitGo | bitgo.com | 🟢 200 (CF proxy, not blocking) | ⚠️ | ❌ | **移动端only** — web不在scope |
| 18 | **Internet Brands** | nolo.com, martindale.com, webmd.com, flyertalk.com | 🟢 (大部分) | ⚠️ | ⭐⭐⭐ | **最佳IDOR目标** |
| 19 | **YNAB** | staging-app.bany.dev, staging-api.bany.dev | 🟢 302 (CF proxy, not blocking) | ⚠️ Castle | ⭐⭐⭐⭐ | Castle封IP，需用户手动注册 |
| 20 | Bitso | bitso.com | 🔴 geoblock | ? | ? | 加密交易所 |
| 21 | City of Vienna | wien.gv.at | ? | ❌ | ⭐ | 政府网站，无用户注册 |
| 22 | Verisign | verisign.com, webwhois.verisign.com | 🟢 200 (no CF) | ❌ | ⭐ | REST API已移除(302重定向)。仅静态企业站+搜索 |
| 23 | Just Eat Takeaway | just-eat.co.uk, takeaway.com | 🔴 CF 403 | ❌ | ❌ | 全部CF JS Challenge |
| 24 | Under Armour | underarmour.com | 🟢 301 (no CF) | ❌ | ❌ | 登录页存在(200)，注册页404 |

IDOR潜力评级: ⭐⭐⭐⭐ = 有注册+无reCAPTCHA+用户数据, ⭐⭐⭐ = 有注册但有障碍, ⭐⭐ = 可能有注册, ⭐ = 无用户系统

## Internet Brands 子品牌详情

| 子品牌 | URL | 状态 | 注册 | 备注 |
|--------|-----|------|------|------|
| WebMD | webmd.com, member.webmd.com | ✅ | ⚠️ | signup 404, signin有register链接, Vue SPA, 有reCAPTCHA |
| Nolo | nolo.com | ✅ | ❌ | /login → 200, /join → 重定向到lead capture (不是用户注册) |
| Martindale | martindale.com | ✅ | ❌ | /register → 重定向后404, 无真实注册页 |
| FlyerTalk | flyertalk.com | 403 | ❌ | CF blocked |
| CarsDirect | carsdirect.com | 403 | ❌ | CF blocked |

## YNAB Staging 详情

**最重要IDOR目标** — 有真实用户数据(budget/transaction)，无reCAPTCHA，注册API已知。

- 注册页: `https://staging-app.bany.dev/users/sign_up`
- 注册API: `POST /api/v1/catalog?operation_name=signupUser`
- 数据格式: `request_data[email]`, `request_data[password]`, `request_data[agreement]=1`, + `authenticity_token` (CSRF)
- 反欺诈: Castle (`email_signup_not_allowed_castle`) — 封特定IP/邮箱域名
- 登录页: `https://staging-app.bany.dev/users/sign_in`
- API: `/api/v1/catalog?operation_name=loginUser`

## 各program赏金范围（已知）

| Program | 最低 | 最高 | 
|---------|------|------|
| Web.com | $125 | $2,500+ |
| Just Eat Takeaway | $100 | $4,500 |
| Under Armour | $125 | $2,500 |
| YNAB | $100 | $3,000 |
| Internet Brands | $100 | $2,000 |
| SnapNames | $250 | $3,000 |
| HostGator LATAM | Points | $2,500 |