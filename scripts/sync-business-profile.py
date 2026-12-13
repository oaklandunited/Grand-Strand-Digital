#!/usr/bin/env python3
"""Bake data/business-profile.json into static HTML + JSON-LD.

Run before deploy (and locally after editing the profile). Values must land in
served HTML — never fetch this file from the browser for SEO-critical copy.

Usage:
  python3 scripts/sync-business-profile.py
  python3 scripts/sync-business-profile.py --check   # exit 1 if HTML would change
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "data" / "business-profile.json"

HTML_PAGES = [
    "index.html",
    "services.html",
    "solutions.html",
    "process.html",
    "clients.html",
    "contact.html",
    "project-brief.html",
    "privacy.html",
]

# Site-owned LocalBusiness constants (not managed by the dashboard profile).
SITE_URL = "https://grandstranddigital.com/"
SITE_LOGO = "https://grandstranddigital.com/logo.png"
SITE_DESCRIPTION = (
    "AI consulting, AI agents, workflow automation, web design, and local SEO "
    "for businesses in Myrtle Beach and along the Grand Strand, from Wilmington "
    "to Pawleys Island."
)
SITE_KNOWS_ABOUT = [
    "Artificial intelligence consulting",
    "AI agents",
    "Workflow automation",
    "Web design",
    "Local SEO",
]
SITE_FOUNDER = {
    "@type": "Person",
    "name": "Gregg Maynard",
    "jobTitle": "Founder",
    "description": "30 years in technology and the legal field.",
    "sameAs": [
        "https://webpalmbeaches.com/",
        "https://techpalmbeaches.com/",
        "https://capitolcodesign.com/",
    ],
}
DEFAULT_AREA_SERVED = [
    {"@type": "City", "name": "Myrtle Beach"},
    {"@type": "City", "name": "North Myrtle Beach"},
    {"@type": "City", "name": "Surfside Beach"},
    {"@type": "City", "name": "Murrells Inlet"},
    {"@type": "City", "name": "Pawleys Island"},
    {"@type": "City", "name": "Conway"},
    {"@type": "City", "name": "Little River"},
    {"@type": "City", "name": "Wilmington"},
    {"@type": "AdministrativeArea", "name": "Grand Strand"},
    {"@type": "State", "name": "South Carolina"},
    {"@type": "State", "name": "North Carolina"},
]

SLOT_RE = re.compile(
    r"<!--bp:([a-z0-9-]+)-->(.*?)<!--/bp:\1-->",
    re.DOTALL,
)


def load_profile() -> dict:
    raw = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    if raw.get("schemaVersion") != 1:
        raise SystemExit(f"Unsupported schemaVersion: {raw.get('schemaVersion')}")
    if raw.get("brandId") != "grand-strand-digital":
        raise SystemExit(f"Unexpected brandId: {raw.get('brandId')}")
    return raw


def permissioned(items: list[dict]) -> list[dict]:
    return [i for i in items if i.get("permissionGranted") is True]


def digits_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def tel_href(phone: str) -> str:
    d = digits_phone(phone)
    if not d:
        return ""
    if d.startswith("1") and len(d) == 11:
        return f"tel:+{d}"
    if len(d) == 10:
        return f"tel:{d}"
    return f"tel:{d}"


def schema_telephone(phone: str) -> str:
    d = digits_phone(phone)
    if not d:
        return ""
    if d.startswith("1") and len(d) == 11:
        return f"+{d[0]}-{d[1:4]}-{d[4:7]}-{d[7:]}"
    if len(d) == 10:
        return f"+1-{d[0:3]}-{d[3:6]}-{d[6:]}"
    return phone.strip()


def esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def is_http_url(url: str) -> bool:
    """Allow only absolute http(s) URLs with a host."""
    try:
        parsed = urlparse((url or "").strip())
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def review_stars_html(review: dict, css_class: str) -> str:
    """Stars only when the profile includes an explicit 1–5 rating."""
    rating = review.get("rating")
    if isinstance(rating, bool) or not isinstance(rating, (int, float)):
        return ""
    if int(rating) != rating or not 1 <= int(rating) <= 5:
        return ""
    stars = "&#9733;" * int(rating)
    return f'<div class="{css_class}">{stars}</div>'


def jsonld_for_html(payload: dict) -> str:
    """Serialize JSON-LD so a profile string cannot close the script tag."""
    body = json.dumps(payload, indent=2, ensure_ascii=False)
    return (
        body.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def display_phone(phone: str) -> str:
    return (phone or "").strip()


def has_street(addr: dict) -> bool:
    return bool((addr or {}).get("street", "").strip())


def has_locality(addr: dict) -> bool:
    a = addr or {}
    return bool(a.get("city", "").strip() or a.get("region", "").strip())


def build_postal_address(addr: dict) -> dict | None:
    a = addr or {}
    city = (a.get("city") or "").strip()
    region = (a.get("region") or "").strip()
    postal = (a.get("postalCode") or "").strip()
    country = (a.get("country") or "").strip() or "US"
    street = (a.get("street") or "").strip()
    if not (street or city or region or postal):
        return None
    out: dict = {"@type": "PostalAddress"}
    if street:
        out["streetAddress"] = street
    if city:
        out["addressLocality"] = city
    if region:
        out["addressRegion"] = region
    if postal:
        out["postalCode"] = postal
    if country:
        out["addressCountry"] = country
    return out


def format_address_lines(addr: dict) -> str:
    a = addr or {}
    lines = []
    street = (a.get("street") or "").strip()
    if street:
        lines.append(esc(street))
    city = (a.get("city") or "").strip()
    region = (a.get("region") or "").strip()
    postal = (a.get("postalCode") or "").strip()
    locality = ", ".join(p for p in (city, region) if p)
    if postal:
        locality = f"{locality} {postal}".strip() if locality else postal
    if locality:
        lines.append(esc(locality))
    country = (a.get("country") or "").strip()
    if country and country.upper() not in {"US", "USA"}:
        lines.append(esc(country))
    return "<br>".join(lines)


def slot_phone_nav(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return f'<a href="{esc(href)}" class="nav-phone">{esc(phone)}</a>'


def slot_phone_footer(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return f'<a href="{esc(href)}" class="footer-phone">{esc(phone)}</a>'


def slot_phone_link(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return f'<a href="{esc(href)}">{esc(phone)}</a>'


def slot_phone_cta(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return (
        f'<a href="{esc(href)}" class="btn-secondary light">'
        f"Call {esc(phone)}</a>"
    )


def slot_phone_or_call(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return (
        f'<a href="{esc(href)}" '
        f'style="font-family:var(--heading);font-size:.85rem;font-weight:700;'
        f'color:var(--accent-ink);letter-spacing:.05em">'
        f"Or call: {esc(phone)}</a>"
    )


def slot_phone_or_call_gold(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return (
        f'<a href="{esc(href)}" '
        f'style="display:block;margin-top:1rem;font-family:var(--heading);'
        f'font-size:.85rem;font-weight:700;color:var(--gold);letter-spacing:.05em">'
        f"Or call: {esc(phone)}</a>"
    )


def slot_phone_display(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    return esc(phone) if phone else ""


def slot_email_link(profile: dict) -> str:
    email = (profile.get("email") or "").strip()
    if not email:
        return ""
    return f'<a href="mailto:{esc(email)}">{esc(email)}</a>'


def slot_gbp_link(profile: dict) -> str:
    url = (profile.get("googleBusinessProfileUrl") or "").strip()
    if not is_http_url(url):
        return ""
    return (
        f'<a href="{esc(url)}" rel="noopener noreferrer" target="_blank">'
        f"Google Business Profile</a>"
    )


def slot_service_area_text(profile: dict) -> str:
    text = (profile.get("serviceArea") or "").strip()
    return esc(text) if text else ""


def slot_contact_phone_block(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return f"""        <div class="contact-method">
          <div class="cm-icon">&#128222;</div>
          <div>
            <h4>Phone</h4>
            <p><a href="{esc(href)}">{esc(phone)}</a></p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">Mon to Fri, 9am to 6pm ET</p>
          </div>
        </div>"""


def slot_contact_email_block(profile: dict) -> str:
    email = (profile.get("email") or "").strip()
    if not email:
        return ""
    return f"""        <div class="contact-method">
          <div class="cm-icon">&#128231;</div>
          <div>
            <h4>Email</h4>
            <p><a href="mailto:{esc(email)}">{esc(email)}</a></p>
            <p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">We reply within one business day</p>
          </div>
        </div>"""


def slot_contact_address_block(profile: dict) -> str:
    addr = profile.get("streetAddress") or {}
    if not has_street(addr):
        return ""
    lines = format_address_lines(addr)
    if not lines:
        return ""
    return f"""        <div class="contact-method">
          <div class="cm-icon">&#127968;</div>
          <div>
            <h4>Address</h4>
            <p>{lines}</p>
          </div>
        </div>"""


def slot_contact_service_area_block(profile: dict) -> str:
    text = (profile.get("serviceArea") or "").strip()
    if not text:
        return ""
    # Split "Lead (detail), tail" without inventing geography.
    primary = text
    secondary = ""
    match = re.match(r"^(.*?)\s*\(([^)]+)\)\s*,?\s*(.*)$", text)
    if match and match.group(1).strip():
        primary = match.group(1).strip()
        detail = match.group(2).strip()
        tail = match.group(3).strip().lstrip(",").strip()
        secondary = f"{detail}, {tail}" if tail else detail
    return f"""        <div class="contact-method">
          <div class="cm-icon">&#128205;</div>
          <div>
            <h4>Service Area</h4>
            <p>{esc(primary)}</p>
            {f'<p style="font-size:.8rem;color:var(--text-muted);margin-top:.15rem">{esc(secondary)}</p>' if secondary else ""}
          </div>
        </div>"""


def slot_contact_gbp_block(profile: dict) -> str:
    url = (profile.get("googleBusinessProfileUrl") or "").strip()
    if not is_http_url(url):
        return ""
    return f"""        <div class="contact-method">
          <div class="cm-icon">&#128506;</div>
          <div>
            <h4>Google Business Profile</h4>
            <p><a href="{esc(url)}" rel="noopener noreferrer" target="_blank">View on Google</a></p>
          </div>
        </div>"""


def slot_clients_strip(profile: dict) -> str:
    clients = permissioned(profile.get("clients") or [])
    if not clients:
        return ""
    items = []
    for c in clients:
        name = (c.get("name") or "").strip()
        if not name:
            continue
        url = (c.get("url") or "").strip()
        style = (
            "font-family:var(--heading);font-weight:700;font-size:.85rem;"
            "letter-spacing:.1em;text-transform:uppercase;color:var(--text-secondary)"
        )
        if is_http_url(url):
            items.append(
                f'<a href="{esc(url)}" rel="noopener noreferrer" style="{style}">{esc(name)}</a>'
            )
        else:
            items.append(f'<span style="{style}">{esc(name)}</span>')
    if not items:
        return ""
    joined = "\n      ".join(items)
    return f"""<section style="padding:2.5rem 0;background:var(--bg-alt);border-top:1px solid var(--border);border-bottom:1px solid var(--border)">
  <div class="container">
    <p style="text-align:center;font-family:var(--heading);font-size:.65rem;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--text-muted);margin-bottom:1.75rem">Working with businesses from Wilmington to Pawleys Island</p>
    <div style="display:flex;justify-content:center;align-items:center;gap:3.5rem;flex-wrap:wrap">
      {joined}
    </div>
  </div>
</section>"""


def slot_reviews_home(profile: dict) -> str:
    reviews = permissioned(profile.get("reviews") or [])
    if not reviews:
        return ""
    cards = []
    for i, r in enumerate(reviews[:6]):
        quote = (r.get("quote") or "").strip()
        author = (r.get("author") or "").strip()
        source = (r.get("source") or "").strip()
        if not quote or not author:
            continue
        stagger = "" if i == 0 else f" stagger-{i}"
        initials = "".join(p[0] for p in author.split()[:2]).upper() or "•"
        role = esc(source) if source else ""
        stars = review_stars_html(r, "testimonial-stars")
        cards.append(
            f"""      <div class="testimonial reveal{stagger}">
        {stars}
        <blockquote>"{esc(quote)}"</blockquote>
        <div class="testimonial-author">
          <div class="testimonial-avatar">{esc(initials)}</div>
          <div>
            <div class="testimonial-name">{esc(author)}</div>
            {f'<div class="testimonial-role">{role}</div>' if role else ""}
          </div>
        </div>
      </div>"""
        )
    if not cards:
        return ""
    return f"""<!-- Testimonials -->
<section id="testimonials">
  <div class="container">
    <div style="text-align:center;max-width:600px;margin:0 auto">
      <div class="section-label reveal" style="justify-content:center">Client Stories</div>
      <h2 class="section-title reveal stagger-1">Grand Strand businesses<br>we work with</h2>
    </div>
    <div class="testimonials-grid">
{chr(10).join(cards)}
    </div>
  </div>
</section>"""


def slot_reviews_clients_page(profile: dict) -> str:
    reviews = permissioned(profile.get("reviews") or [])
    if not reviews:
        return ""
    blocks = []
    for r in reviews:
        quote = (r.get("quote") or "").strip()
        author = (r.get("author") or "").strip()
        source = (r.get("source") or "").strip()
        if not quote or not author:
            continue
        stars = review_stars_html(r, "ft-stars")
        blocks.append(
            f"""    <div class="featured-testimonial reveal">
      <div class="ft-visual">
        <div class="big-quote">"</div>
        <div class="ft-name">{esc(author)}</div>
        {f'<div class="ft-role">{esc(source)}</div>' if source else ""}
        {stars}
      </div>
      <div class="ft-content">
        <blockquote>"{esc(quote)}"</blockquote>
      </div>
    </div>"""
        )
    if not blocks:
        return ""
    return f"""<!-- Featured Reviews (permissioned) -->
<section>
  <div class="container">
    <div class="section-center" style="margin-bottom:3rem">
      <div class="section-label reveal">Featured Reviews</div>
      <h2 class="section-title reveal stagger-1">What our clients say about Grand Strand Digital</h2>
    </div>
{chr(10).join(blocks)}
  </div>
</section>"""


def slot_awards(profile: dict) -> str:
    awards = profile.get("awards") or []
    items = []
    for a in awards:
        title = (a.get("title") or "").strip()
        if not title:
            continue
        issuer = (a.get("issuer") or "").strip()
        url = (a.get("url") or "").strip()
        date = (a.get("date") or "").strip()
        meta = ", ".join(p for p in (issuer, date) if p)
        title_html = (
            f'<a href="{esc(url)}" rel="noopener noreferrer" target="_blank">{esc(title)}</a>'
            if is_http_url(url)
            else esc(title)
        )
        items.append(
            f"""      <li style="margin:.75rem 0">
        <strong>{title_html}</strong>
        {f'<span style="color:var(--text-muted)"> — {esc(meta)}</span>' if meta else ""}
      </li>"""
        )
    if not items:
        return ""
    return f"""<section style="padding:3.5rem 0">
  <div class="container" style="max-width:720px">
    <div class="section-label reveal">Awards &amp; Press</div>
    <h2 class="section-title reveal stagger-1">Recognition</h2>
    <ul style="list-style:none;padding:0;margin:1.5rem 0 0">
{chr(10).join(items)}
    </ul>
  </div>
</section>"""


def slot_cta_call_line(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    name = (profile.get("legalName") or "Grand Strand Digital").strip()
    if not href:
        return ""
    return (
        f'<p class="reveal stagger-4" style="margin-top:1rem;font-size:.8rem;'
        f'color:rgba(255,255,255,.4)">Or call {esc(name)} at '
        f'<a href="{esc(href)}" style="color:var(--gold);font-weight:700">'
        f"{esc(phone)}</a>.</p>"
    )


def slot_contact_hero_blurb(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    if phone:
        body = (
            "Tell us about your business and we'll come to the call with ideas. "
            f"Fill out the form or call {esc(phone)}. We reply to every inquiry "
            "within one business day."
        )
    else:
        body = (
            "Tell us about your business and we'll come to the call with ideas. "
            "Fill out the form and we reply to every inquiry within one business day."
        )
    return f'<p class="reveal stagger-2">{body}</p>'


def contact_page_description(profile: dict) -> str:
    base = (
        "Book a free 30-minute AI and web strategy call. Serving Myrtle Beach, "
        "Conway, North Myrtle Beach, and Wilmington."
    )
    phone = display_phone(profile.get("phone", ""))
    return f"{base} Call {phone}." if phone else base


def slot_contact_meta_description(profile: dict) -> str:
    return (
        f'<meta name="description" content="{esc(contact_page_description(profile))}">'
    )


def slot_contact_og_description(profile: dict) -> str:
    return (
        '<meta property="og:description" '
        f'content="{esc(contact_page_description(profile))}">'
    )


def slot_contact_success_call(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return (
        '<p style="margin-top:1rem;font-size:.9rem">Can\'t wait? Call us now at '
        f'<a href="{esc(href)}" style="color:var(--accent-ink);font-weight:700">'
        f"{esc(phone)}</a></p>"
    )


def slot_phone_link_accent(profile: dict) -> str:
    phone = display_phone(profile.get("phone", ""))
    href = tel_href(phone)
    if not href:
        return ""
    return (
        f'<a href="{esc(href)}" style="color:var(--accent-ink);font-weight:700">'
        f"{esc(phone)}</a>"
    )


def slot_privacy_contact_line(profile: dict) -> str:
    email = (profile.get("email") or "").strip()
    phone = display_phone(profile.get("phone", ""))
    parts = []
    if email:
        parts.append(f'<a href="mailto:{esc(email)}">{esc(email)}</a>')
    if phone:
        href = tel_href(phone)
        parts.append(f'<a href="{esc(href)}">{esc(phone)}</a>')
    if not parts:
        body = (
            "Contact us through the form on this site. Our service area is centered "
            "on Myrtle Beach and the Grand Strand (Wilmington to Pawleys Island), "
            "and we also work with clients nationwide by video call."
        )
        return f"<p>{body}</p>"
    contact = " or ".join(parts)
    area = (profile.get("serviceArea") or "").strip()
    if area and "nationwide" not in area.lower():
        area_bit = (
            f" Our service area is centered on {esc(area)}, and we also work with "
            "clients nationwide by video call."
        )
    elif area:
        area_bit = f" Our service area is centered on {esc(area)}."
    else:
        area_bit = (
            " Our service area is centered on Myrtle Beach and the Grand Strand "
            "(Wilmington to Pawleys Island), and we also work with clients "
            "nationwide by video call."
        )
    hours = " (Mon to Fri, 9am to 6pm ET)" if phone else ""
    return f"<p>Contact us at {contact}{hours}.{area_bit}</p>"


def slot_privacy_rights_line(profile: dict) -> str:
    email = (profile.get("email") or "").strip()
    phone = display_phone(profile.get("phone", ""))
    bits = []
    if email:
        bits.append(f'emailing <a href="mailto:{esc(email)}">{esc(email)}</a>')
    if phone:
        href = tel_href(phone)
        bits.append(f'calling <a href="{esc(href)}">{esc(phone)}</a>')
    if not bits:
        body = (
            "You may request access to or deletion of personal information we hold "
            "about you via the contact form on this site. We will respond as "
            "required by applicable law."
        )
        return f"<p>{body}</p>"
    joined = " or ".join(bits)
    return (
        "<p>You may request access to or deletion of personal information we hold "
        f"about you by {joined}. We will respond as required by applicable law.</p>"
    )


def slot_privacy_contact_list(profile: dict) -> str:
    email = (profile.get("email") or "").strip()
    phone = display_phone(profile.get("phone", ""))
    items = []
    if email:
        items.append(
            f'        <li>Email: <a href="mailto:{esc(email)}">{esc(email)}</a></li>'
        )
    if phone:
        href = tel_href(phone)
        items.append(
            f'        <li>Phone: <a href="{esc(href)}">{esc(phone)}</a></li>'
        )
    gbp = (profile.get("googleBusinessProfileUrl") or "").strip()
    if is_http_url(gbp):
        items.append(
            f'        <li>Google Business Profile: <a href="{esc(gbp)}" '
            f'rel="noopener noreferrer" target="_blank">View listing</a></li>'
        )
    return "\n".join(items)


def build_local_business(profile: dict) -> dict:
    name = (profile.get("legalName") or "Grand Strand Digital").strip()
    node: dict = {
        "@context": "https://schema.org",
        "@type": ["LocalBusiness", "ProfessionalService"],
        "@id": "https://grandstranddigital.com/#business",
        "name": name,
        "url": SITE_URL,
        "logo": SITE_LOGO,
        "image": SITE_LOGO,
        "description": SITE_DESCRIPTION,
        "areaServed": list(DEFAULT_AREA_SERVED),
        "knowsAbout": list(SITE_KNOWS_ABOUT),
        "founder": dict(SITE_FOUNDER),
    }
    tel = schema_telephone(profile.get("phone", ""))
    if tel:
        node["telephone"] = tel
    email = (profile.get("email") or "").strip()
    if email:
        node["email"] = email
    postal = build_postal_address(profile.get("streetAddress") or {})
    if postal:
        node["address"] = postal
    service_area = (profile.get("serviceArea") or "").strip()
    if service_area:
        # Keep structured places; also expose free-text area for clarity.
        node["areaServed"] = list(DEFAULT_AREA_SERVED) + [service_area]
    gbp = (profile.get("googleBusinessProfileUrl") or "").strip()
    if is_http_url(gbp):
        node["sameAs"] = [gbp]
    awards = [
        (a.get("title") or "").strip()
        for a in (profile.get("awards") or [])
        if (a.get("title") or "").strip()
    ]
    if len(awards) == 1:
        node["award"] = awards[0]
    elif len(awards) > 1:
        node["award"] = awards
    return node


def build_review_nodes(profile: dict) -> list[dict]:
    nodes = []
    for r in permissioned(profile.get("reviews") or []):
        quote = (r.get("quote") or "").strip()
        author = (r.get("author") or "").strip()
        if not quote or not author:
            continue
        node = {
            "@type": "Review",
            "itemReviewed": {"@id": "https://grandstranddigital.com/#business"},
            "reviewBody": quote,
            "author": {"@type": "Person", "name": author},
        }
        source = (r.get("source") or "").strip()
        if source:
            node["publisher"] = {"@type": "Organization", "name": source}
        nodes.append(node)
    return nodes


def slot_jsonld_business(profile: dict) -> str:
    business = build_local_business(profile)
    reviews = build_review_nodes(profile)
    if reviews:
        payload = {
            "@context": "https://schema.org",
            "@graph": [business] + reviews,
        }
        # Avoid duplicating @context on the business node inside @graph
        business_copy = {k: v for k, v in business.items() if k != "@context"}
        payload["@graph"][0] = business_copy
    else:
        payload = business
    body = jsonld_for_html(payload)
    return f'<script type="application/ld+json">\n{body}\n</script>'


SLOTS = {
    "phone-nav": slot_phone_nav,
    "phone-footer": slot_phone_footer,
    "phone-link": slot_phone_link,
    "phone-link-accent": slot_phone_link_accent,
    "contact-meta-description": slot_contact_meta_description,
    "contact-og-description": slot_contact_og_description,
    "contact-success-call": slot_contact_success_call,
    "phone-cta": slot_phone_cta,
    "phone-or-call": slot_phone_or_call,
    "phone-or-call-gold": slot_phone_or_call_gold,
    "phone-display": slot_phone_display,
    "email-link": slot_email_link,
    "gbp-link": slot_gbp_link,
    "service-area-text": slot_service_area_text,
    "contact-phone-block": slot_contact_phone_block,
    "contact-email-block": slot_contact_email_block,
    "contact-address-block": slot_contact_address_block,
    "contact-service-area-block": slot_contact_service_area_block,
    "contact-gbp-block": slot_contact_gbp_block,
    "clients-strip": slot_clients_strip,
    "reviews-home": slot_reviews_home,
    "reviews-clients-page": slot_reviews_clients_page,
    "awards": slot_awards,
    "cta-call-line": slot_cta_call_line,
    "contact-hero-blurb": slot_contact_hero_blurb,
    "privacy-contact-line": slot_privacy_contact_line,
    "privacy-rights-line": slot_privacy_rights_line,
    "privacy-contact-list": slot_privacy_contact_list,
    "jsonld-business": slot_jsonld_business,
}


def apply_slots(content: str, profile: dict) -> str:
    def repl(match: re.Match) -> str:
        name = match.group(1)
        if name not in SLOTS:
            raise SystemExit(f"Unknown business-profile slot: {name}")
        inner = SLOTS[name](profile)
        return f"<!--bp:{name}-->{inner}<!--/bp:{name}-->"

    return SLOT_RE.sub(repl, content)


def sync_file(path: Path, profile: dict) -> bool:
    original = path.read_text(encoding="utf-8")
    if "<!--bp:" not in original:
        return False
    updated = apply_slots(original, profile)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def check_file(path: Path, profile: dict) -> bool:
    """Return True if file would change."""
    original = path.read_text(encoding="utf-8")
    if "<!--bp:" not in original:
        return False
    return apply_slots(original, profile) != original


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if any HTML file is out of sync with the profile",
    )
    args = parser.parse_args()
    profile = load_profile()

    changed = []
    for name in HTML_PAGES:
        path = ROOT / name
        if not path.exists():
            raise SystemExit(f"Missing page: {path}")
        if args.check:
            if check_file(path, profile):
                changed.append(name)
        else:
            if sync_file(path, profile):
                changed.append(name)

    if args.check:
        if changed:
            print("Business profile HTML out of sync:", ", ".join(changed))
            print("Run: python3 scripts/sync-business-profile.py")
            return 1
        print("Business profile HTML is in sync.")
        return 0

    if changed:
        print("Updated:", ", ".join(changed))
    else:
        print("No HTML changes (already in sync).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
