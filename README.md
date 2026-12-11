# Grand Strand Digital

Marketing site for [Grand Strand Digital](https://grandstranddigital.com) — AI consulting, automation, and web design for Myrtle Beach and Grand Strand businesses.

Static HTML/CSS/JS hosted on SiteGround. Deploy notes: [`docs/siteground-deployment.md`](docs/siteground-deployment.md).

## Microsoft Clarity (analytics)

Session analytics via Microsoft Clarity, loaded only after visitor consent.

- **Project ID:** `zrfga6n0cj`, defined once as `CLARITY_PROJECT_ID` in [`clarity-consent.js`](clarity-consent.js).
- **Consent:** Public pages include that shared script. First visit shows an Accept / Decline bar (with a Learn more link to the privacy policy). The choice is stored in `localStorage` under `gsd-analytics-consent`. Clarity’s tag and Consent API (`consentv2`) run only after Accept (`analytics_Storage` granted, `ad_Storage` denied). Global Privacy Control and Do Not Track skip the tag. Sensitive forms use `data-clarity-mask="true"` (contact, homepage CTA, project brief + brief output). Visitors can clear the choice via **Reset cookie choice** on [`privacy.html`](privacy.html).
- **Insights:** [clarity.microsoft.com](https://clarity.microsoft.com) → project **zrfga6n0cj**.
- **CSP:** Root [`.htaccess`](.htaccess) allows `https://www.clarity.ms`, `https://*.clarity.ms`, and `https://c.bing.com` for scripts and network calls.
- **Privacy policy (published):** [`privacy.html`](privacy.html) — owner-reviewed, Last updated December 11, 2026. Documents forms, Clarity, cookies, and contact details. Linked from public footers and the analytics consent banner; listed in [`sitemap.xml`](sitemap.xml); indexable (no `noindex`).
