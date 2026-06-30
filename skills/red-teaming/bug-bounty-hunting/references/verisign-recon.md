# Verisign Bug Bounty Recon

## Program
- **Bugcrowd**: `bugcrowd.com/engagements/verisign`
- **ScopeRank**: 4
- **Reward**: $100-$10,000

## Key Targets
- www.verisign.com — Apache, static site with JSON data endpoints
- webwhois.verisign.com — Java JSP WHOIS application (traditional web app)

## webwhois.verisign.com Architecture
- Apache + Tomcat (Java/JSP)
- jQuery 3.5.1 + Bootstrap + Handlebars
- JSESSIONID cookies (Java sessions)
- SAML SSO via Keycloak (ssoapprod.vrsn.com, realm: Verisign)
- ~~REST API: `/webwhois-ui/rest/whois`, `/webwhois-ui/rest/epp/statuscode/`~~ **GONE as of May 29, 2026** — all REST endpoints now HTTP 302 to `verisigninc.com` marketing page
- ~~WADL API discovery at `/rest/application.wadl?detail=true`~~ — returns empty result
- Authenticated WHOIS: `/webwhois-ui/authenticated/` — now 302 redirect same as REST endpoints
- Input params: `userInput`, `thinlookup` for search

## May 2026 Recon Update
- **REST API removed**: `/rest/whois`, `/rest/authenticated`, `/rest/authenticated/domains`, `/rest/authenticated/domains_thick_lookup` all HTTP 302 → `verisigninc.com`
- **WADL empty**: `GET /rest/application.wadl?detail=true` returns no resources
- **Main site**: `www.verisign.com` is S3+CloudFront static site. Only functional endpoint: search form at `/search/`
- **sitemap.xml** accessible (reveals all pages — corporate only, no hidden endpoints)
- **`.env`** returns HTTP 403 (S3 bucket policy: file exists but blocked, not 404)

## Findings
- **JSESSIONID hostname leak**: cookie suffix reveals `webwhoisapp2.prod-wwhois.va3.vrsn.com` and `de4.vrsn.com`
- **SAML SSO config exposure**: Base64 SAMLRequest in authenticated page HTML reveals internal Keycloak server URL
- No CORS issues on main site

## Data Centers
From cookie rotation:
- va3.vrsn.com — Virginia, USA
- de4.vrsn.com — Germany/Frankfurt