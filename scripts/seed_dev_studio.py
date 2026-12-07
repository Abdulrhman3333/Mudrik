"""Create "Mudrik Dev Studio": the team's development studio for testing the platform, focused on
marketplaces, with Apple Pay and Saudi government integrations. All numbers are the team's own
estimates for testing (labelled in the catalog notes), not a real company's prices.

Run once from the repo root (uses DATABASE_URL from .env, like the API):

    python -m scripts.seed_dev_studio

Fixed test sign-in (team use only; change it or delete the studio before a public deployment):
    email dev@mudrik.studio   password MudrikDev2026
Client link afterwards: /start/mudrik-dev
"""
from __future__ import annotations

import argparse
import sys

from backend.settings import load_env_file

load_env_file()

from sqlalchemy import delete, insert, update  # noqa: E402

from backend.db import schema as db  # noqa: E402
from backend.db.schema import make_engine  # noqa: E402
from backend.schemas import CatalogRow, PastProject  # noqa: E402
from backend.services.auth import AccountError, Accounts  # noqa: E402
from backend.services.company import CompanyStore  # noqa: E402

SLUG, NAME = 'mudrik-dev', 'Mudrik Dev Studio'
DEV_EMAIL, DEV_PASSWORD = 'dev@mudrik.studio', 'MudrikDev2026'  # test account, see the docstring
NOTE = 'Team estimate for testing'
IOS_ANDROID = ['ios', 'android']
ALL = ['ios', 'android', 'web']

# Sample catalog rows this studio does differently (status, effort).
OVERRIDES = {
    'apple_pay': {'status': 'supported', 'effort_hours_min': 12, 'effort_hours_max': 24,
                  'notes': 'Done in many apps; needs the client\'s Apple merchant ID and a Saudi PSP (HyperPay, Moyasar or Tap)'},
    'nafath_verification': {'status': 'supported', 'effort_hours_min': 24, 'effort_hours_max': 40,
                            'notes': 'Integrated through an approved Nafath gateway; client provides the service agreement'},
    'mada_payment': {'status': 'supported'},
    'stc_pay': {'status': 'supported'},
}


def row(id, name, category, hmin, hmax, description, platforms=ALL, requires=(), status='supported',
        variant_group=None, notes=NOTE):
    return {'id': id, 'name': name, 'category': category, 'description': description, 'platforms': list(platforms),
            'effort_hours_min': hmin, 'effort_hours_max': hmax, 'requires': list(requires),
            'variant_group': variant_group, 'status': status, 'notes': notes}


ADDITIONS = [
    # ---- marketplace (multi-vendor) -----------------------------------------------------------------
    row('vendor_onboarding', 'Seller sign-up and onboarding', 'listings', 24, 40,
        'Sellers register, add store name, logo, bank IBAN and documents', requires=['user_profile']),
    row('vendor_verification_cr', 'Seller verification (commercial registration)', 'listings', 24, 48,
        'Check the seller\'s CR number through Wathq', requires=['vendor_onboarding', 'wathq_cr_lookup']),
    row('vendor_dashboard', 'Seller dashboard', 'listings', 60, 110,
        'Sellers manage products, orders, stock and earnings (web)', platforms=['web'], requires=['vendor_onboarding']),
    row('vendor_storefront', 'Seller store page', 'listings', 16, 30,
        'Public page per seller with products, rating and policies', requires=['vendor_onboarding', 'listing_feed']),
    row('inventory_management', 'Stock and variants', 'listings', 24, 44,
        'Quantities, sizes and colours per product; out-of-stock handling', requires=['vendor_dashboard']),
    row('marketplace_cart', 'Multi-seller cart', 'listings', 24, 40,
        'One cart with items from several sellers, split into one order per seller', requires=['listing_detail']),
    row('split_payments', 'Split payments to sellers', 'listings', 40, 70,
        'Customer pays once; the platform splits the amount per seller', requires=['marketplace_cart', 'mada_payment'],
        status='needs_provider_setup', notes='Needs a PSP with marketplace split support (for example Tap or HyperPay)'),
    row('commission_engine', 'Platform commission', 'listings', 20, 36,
        'Commission per category or seller, deducted before payout', requires=['split_payments']),
    row('seller_payouts', 'Seller payouts', 'listings', 24, 44,
        'Weekly or on-demand payouts to the seller\'s IBAN with statements', requires=['commission_engine'],
        status='needs_provider_setup', notes='Bank transfer through the PSP; settlement terms come from the client'),
    row('escrow_hold', 'Hold payment until delivery', 'listings', 24, 40,
        'Money is released to the seller only after the buyer confirms delivery', requires=['split_payments']),
    row('offers_bidding', 'Make an offer / bidding', 'listings', 30, 56,
        'Buyers send offers; sellers accept, counter or decline', requires=['listing_detail', 'in_app_chat'],
        variant_group='pricing_mode'),
    row('auction_listings', 'Timed auctions', 'listings', 50, 90,
        'Listings with a closing time and live highest bid', requires=['listing_detail', 'push_notifications'],
        variant_group='pricing_mode'),
    row('shipping_integration', 'Shipping companies', 'listings', 30, 56,
        'Create shipments and track them with SMSA, Aramex or SPL', requires=['marketplace_cart'],
        status='needs_provider_setup', notes='Needs the client\'s carrier accounts'),
    row('returns_disputes', 'Returns and disputes', 'listings', 30, 54,
        'Buyer opens a return or dispute; admin decides; refund through the PSP', requires=['marketplace_cart']),
    row('seller_ratings', 'Seller ratings', 'listings', 12, 22,
        'Buyers rate the seller after delivery', requires=['ratings_reviews', 'vendor_storefront']),
    row('wishlist_follow_store', 'Wishlist and follow a store', 'listings', 10, 18,
        'Save products and follow sellers for new items', requires=['favorites']),
    row('marketplace_admin', 'Marketplace admin panel', 'listings', 60, 110,
        'Approve sellers, moderate listings, manage commissions, disputes and reports', platforms=['web'],
        requires=['admin_dashboard_basic']),
    row('bnpl_tabby_tamara', 'Buy now, pay later (Tabby / Tamara)', 'shared', 20, 36,
        'Instalment checkout with Tabby or Tamara', requires=['mada_payment'], status='needs_provider_setup',
        notes='Needs the client\'s merchant account with the provider'),
    # ---- Saudi government integrations ------------------------------------------------------------
    row('wathq_cr_lookup', 'Commercial registration lookup (Wathq)', 'shared', 16, 30,
        'Fetch company details from the CR number', status='needs_provider_setup',
        notes='Needs a Wathq API subscription'),
    row('national_address', 'National Address (SPL)', 'shared', 12, 24,
        'Pick and validate a Saudi National Address', requires=['location_picker'], status='needs_provider_setup',
        notes='Needs an SPL National Address API key'),
    row('zatca_einvoice', 'ZATCA e-invoicing (Fatoora)', 'shared', 40, 80,
        'Phase 2 compliant invoices with QR code, reported to ZATCA', status='needs_provider_setup',
        notes='Needs the client\'s ZATCA onboarding (CSID)'),
    row('sadad_payment', 'SADAD bill payment', 'shared', 24, 44,
        'Issue SADAD bills for government-style payments', status='needs_provider_setup',
        notes='Needs a biller account through a bank'),
    row('absher_style_services', 'Government e-services flow', 'shared', 60, 120,
        'Request, track and receive a service: forms, attachments, status steps and notifications',
        requires=['nafath_verification', 'push_notifications']),
    row('gov_e_signature', 'Electronic signature', 'shared', 24, 48,
        'Sign documents with a certified Saudi e-signature provider', requires=['nafath_verification'],
        status='needs_provider_setup', notes='Needs a licensed e-signature provider'),
    row('dga_design_standards', 'DGA digital design standards', 'shared', 16, 32,
        'Accessible Arabic-first UI following the Digital Government Authority guidelines', requires=['bilingual_ar_en']),
    row('pdpl_consent', 'PDPL privacy consent', 'shared', 10, 20,
        'Consent screens, privacy notice and data export or delete requests (Saudi PDPL)'),
]

PAST = [
    ('mp-handmade', 'Handmade crafts marketplace', 'listings',
     ['listing_feed', 'listing_detail', 'vendor_onboarding', 'vendor_storefront', 'marketplace_cart', 'split_payments',
      'commission_engine', 'apple_pay', 'mada_payment', 'seller_ratings', 'shipping_integration'], 980, 16),
    ('mp-used-electronics', 'Used electronics marketplace', 'listings',
     ['listing_feed', 'listing_detail', 'listing_gallery', 'offers_bidding', 'in_app_chat', 'escrow_hold',
      'returns_disputes', 'nafath_verification', 'mada_payment'], 860, 14),
    ('mp-b2b-supplies', 'B2B restaurant supplies marketplace', 'listings',
     ['vendor_onboarding', 'vendor_verification_cr', 'wathq_cr_lookup', 'vendor_dashboard', 'inventory_management',
      'marketplace_cart', 'zatca_einvoice', 'seller_payouts', 'marketplace_admin'], 1240, 20),
    ('gov-permits', 'Municipal permits app', 'booking',
     ['nafath_verification', 'absher_style_services', 'national_address', 'sadad_payment', 'dga_design_standards',
      'push_notifications'], 1100, 18),
    ('ord-specialty-coffee', 'Specialty coffee ordering', 'ordering',
     ['phone_otp_login', 'menu_catalog', 'cart', 'checkout_pickup', 'apple_pay', 'mada_payment', 'loyalty_stamps'], 360, 8),
]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--email', default=DEV_EMAIL, help=f'Admin account (default {DEV_EMAIL})')
    p.add_argument('--password', default=DEV_PASSWORD, help='Admin password (default: the fixed test password)')
    args = p.parse_args(argv)

    engine = make_engine()
    companies, accounts = CompanyStore(engine), Accounts(engine)
    if SLUG in companies.ids():
        sys.exit(f'{NAME} already exists. Add a user: python -m scripts.create_studio --add-user --slug {SLUG} --email ...')
    companies.create_company(NAME, SLUG, ['app_maker'])
    catalog = []
    for r in companies.get(SLUG)['catalog']:
        catalog.append(CatalogRow.model_validate({**r, **OVERRIDES.get(r['id'], {})}).model_dump())
    known = {r['id'] for r in catalog}
    for r in ADDITIONS:
        catalog.append(CatalogRow.model_validate(r).model_dump())
        known.add(r['id'])
    missing = {d for r in catalog for d in r['requires'] if d not in known}
    assert not missing, missing
    projects = [PastProject.model_validate({'id': i, 'title': t, 'category': c, 'description': t, 'features': f,
                                            'platforms': ['ios', 'android'], 'actual_hours': h, 'duration_weeks': w,
                                            'demo_data': True}).model_dump() for i, t, c, f, h, w in PAST]
    with engine.begin() as conn:
        CompanyStore._write_catalog(conn, SLUG, catalog)
        conn.execute(delete(db.past_projects).where(db.past_projects.c.company_id == SLUG))
        for i, pr in enumerate(projects):
            conn.execute(insert(db.past_projects).values(company_id=SLUG, id=pr['id'], position=i, project=pr))
        conn.execute(update(db.companies).where(db.companies.c.id == SLUG).values(
            catalog_source='Mudrik Dev Studio catalog: team test data (marketplaces, Apple Pay, government integrations)'))
    try:
        accounts.create_user(args.email, args.password, 'admin', name='Dev studio admin', company_id=SLUG)
    except AccountError as exc:
        sys.exit(str(exc))
    print(f'{NAME} ready: {len(catalog)} catalog features ({len(ADDITIONS)} marketplace and government additions), '
          f'{len(projects)} past projects. Sign in: {args.email} / {args.password}. Database: {engine.dialect.name}. '
          f'Client link: http://localhost:3000/start/{SLUG}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
