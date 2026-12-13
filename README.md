# Grand Strand Digital

Marketing site for [Grand Strand Digital](https://grandstranddigital.com) — AI consulting, automation, and web design for Myrtle Beach and Grand Strand businesses.

Static HTML/CSS/JS hosted on SiteGround. Deploy notes: [`docs/siteground-deployment.md`](docs/siteground-deployment.md).

## Business profile (NAP + proof)

Shared contact and permissioned proof facts live in [`data/business-profile.json`](data/business-profile.json) (schema v1). A build-safe sync step bakes those values into the served HTML and JSON-LD — there is **no client-side fetch** of this file (Googlebot must see address, phone, email, GBP, awards, and permissioned reviews/clients in the HTML).

### How Publish from the marketing dashboard updates this site

1. In [gm-marketing-dashboard](https://github.com/oaklandunited/gm-marketing-dashboard), open **Profile** for Grand Strand Digital, edit NAP / awards / reviews / clients, and save the draft (browser `localStorage`).
2. Click **Publish to site**. The dashboard API (with `GITHUB_TOKEN` + `DASHBOARD_PUBLISH_SECRET`) opens a PR on this repo that updates only `data/business-profile.json` (bumps `version`, sets `publishedAt`).
3. Merge that PR into `main` (or let the usual review path finish).
4. On deploy to SiteGround, GitHub Actions runs `python3 scripts/sync-business-profile.py`, which rewrites `<!--bp:…-->` slots in the public HTML (nav/footer phone, contact blocks, LocalBusiness / Review / award JSON-LD, optional awards/reviews/clients sections). Empty or unpermissioned fields are omitted so nothing renders blank or fake.
5. `data/` and `scripts/` are not uploaded to `public_html`; only the baked HTML is.

Locally after editing the JSON by hand:

```bash
python3 scripts/sync-business-profile.py          # write HTML
python3 scripts/sync-business-profile.py --check  # CI drift check
```

## Microsoft Clarity (analytics)

Session analytics via Microsoft Clarity, loaded only after visitor consent.

- **Project ID:** `zrfga6n0cj`, defined once as `CLARITY_PROJECT_ID` in [`clarity-consent.js`](clarity-consent.js).
- **Consent:** Public pages include that shared script. First visit shows an Accept / Decline bar (with a Learn more link to the privacy policy). The choice is stored in `localStorage` under `gsd-analytics-consent`. Clarity’s tag and Consent API (`consentv2`) run only after Accept (`analytics_Storage` granted, `ad_Storage` denied). Global Privacy Control and Do Not Track skip the tag. Sensitive forms use `data-clarity-mask="true"` (contact, homepage CTA, project brief + brief output). Visitors can clear the choice via **Reset cookie choice** on [`privacy.html`](privacy.html).
- **Insights:** [clarity.microsoft.com](https://clarity.microsoft.com) → project **zrfga6n0cj**.
- **CSP:** Root [`.htaccess`](.htaccess) allows `https://www.clarity.ms`, `https://*.clarity.ms`, and `https://c.bing.com` for scripts and network calls.
- **Privacy policy (published):** [`privacy.html`](privacy.html) — owner-reviewed, Last updated December 11, 2026. Documents forms, Clarity, cookies, and contact details. Linked from public footers and the analytics consent banner; listed in [`sitemap.xml`](sitemap.xml); indexable (no `noindex`).
