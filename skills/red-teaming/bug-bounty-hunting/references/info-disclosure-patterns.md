# Internal Infrastructure Disclosure Patterns

Techniques for discovering internal infrastructure from publicly accessible responses. These are low-severity (P5) but quick wins when deeper findings aren't available.

## 1. JSESSIONID Cookie Hostname Leak (Java Apps)

Java application servers (Tomcat, JBoss, WebLogic) often append internal hostnames to session cookies:

```bash
curl -skI https://app.target.com/ | grep Set-Cookie
# JSESSIONID=XXXX.webwhoisapp2.prod-wwhois.va3.vrsn.com

# Try multiple requests to get different backend servers (load balancer rotation):
for i in $(seq 1 5); do
  curl -skI https://app.target.com/ 2>&1 | grep -oP 'JSESSIONID=[^;]+'
done
```

**What it reveals:**
- Application instance name: `webwhoisapp2`
- Environment: `prod`
- Service name: `wwhois`
- Data center code: `va3` (Virginia), `de4` (Germany)
- Internal domain: `vrsn.com`

**Variations:**
- `.prod-wwhois.de4.vrsn.com` — prod env, service wwhois, DC de4
- `.stg-app1.use1.internal` — staging env, app1, us-east-1, internal domain
- `.node1.prod.nyc3.company.net` — node1, prod, NYC DC

## 2. SAML SSO Configuration in HTML Auto-Submit Forms

When a page auto-submits a SAML authentication form, the SAMLRequest contains the internal SSO server:

```bash
# Get authenticated page
curl -sk https://webwhois.verisign.com/webwhois-ui/authenticated/

# Extract SAMLRequest (Base64)
echo "<base64>" | base64 -d 2>/dev/null || python3 -c "
import base64
print(base64.b64decode('<base64>').decode('utf-8'))
"
```

**SAML XML reveals:**
- **Destination**: `https://ssoapprod.vrsn.com/auth/realms/Verisign/broker/verisign`
  - SSO technology: Keycloak (identified by `/auth/realms/` URL pattern)
  - Internal SSO domain: `ssoapprod.vrsn.com`
  - Realm: `Verisign`
  - Broker: `verisign`
- **Issuer**: The SP (Service Provider) identifier
- **ACS URL**: Where the SAML response is posted back

## 3. CSP Header Infrastructure Enumeration

CSP headers often list internal services and S3 buckets:

```bash
curl -skI https://target.com/ | grep -i 'content-security-policy'
```

**Look for:**
- **S3 buckets**: `bany-staging-evergreen.s3.amazonaws.com`, `bany-user-images-develop.s3.amazonaws.com`
- **Internal staging domains**: `analytics.bany.dev`, `experiments.bany.dev`
- **Internal CDNs**: `user-images.banyassets.dev`
- **Environment tags in report-uri**: `ddtags=env%3Astaging` (Datadog CSP reporting)

**Real-world example — YNAB staging:**
```
connect-src ... bany-staging-evergreen.s3.amazonaws.com analytics.bany.dev experiments.bany.dev;
img-src ... bany-user-images-develop.s3.amazonaws.com https://user-images.banyassets.dev/;
report-uri ...?ddtags=env%3Astaging%2Cservice%3Aynab-api%2Cversion%3A26.68
```

This mapped YNAB's entire staging infrastructure including:
- Production internal domain: `bany.dev`
- Dev S3 bucket: `bany-user-images-develop`
- Staging S3 bucket: `bany-staging-evergreen`
- Internal analytics: `analytics.bany.dev`
- Internal experiments platform: `experiments.bany.dev`

## 4. Heroku Infrastructure Headers

Heroku apps expose internal routing infrastructure in every response:

```bash
curl -skI https://app.target.com/ | grep -i heroku
# heroku-dyno-id: cd40a671-a317-44ee-9777-b330b4de1731
# heroku-dyno-name: web.2
# heroku-desired-backends: 3
# heroku-router-availability-zone: us-east-1c
# heroku-router-instance-name: router.2451738
# via: 2.0 heroku-router
```

Reveals: number of dynos, AWS AZ, router instances.

## 5. Datadog RUM Key in CSP

```bash
curl -skI https://app.target.com/ | grep -oP 'dd-api-key=[^&"\\s]+'
# dd-api-key=pub38e4fa6a7aacc9486a49bc8aa991fd48
```

While public RUM keys (`pub*` prefix) are not secrets by design, their presence in every page's CSP header is unnecessary information disclosure. Combine with `ddtags` for environment/service version info:

```bash
curl -skI https://staging-app.bany.dev/ | grep -oP 'ddtags=[^&"\\s]+'
# ddtags=env%3Astaging%2Cservice%3Aynab-api%2Cversion%3A26.74
```

This reveals: environment (staging), service (ynab-api), and exact deployment version (26.74) — enabling targeted attacks against known vulnerabilities in specific version ranges.

**⚠️ Datadog `pub` keys are NOT reportable as secret exposure** — programs treat them as intentionally public. The finding is infrastructure disclosure (P5), not credential leak. Focus the report on internal architecture mapping: S3 buckets, staging domains, internal analytics endpoints, and version information leaked through the CSP.

## Reporting

VRT: `Sensitive Data Exposure → Disclosure of Secrets → Intentionally Public, Sample or Invalid` (P5)
or: `Server Security Misconfiguration → Fingerprinting/Banner Disclosure` (P5)

These are always P5 (Informational). Submit them when you find nothing else — they build report volume while you wait for higher-severity triage feedback.