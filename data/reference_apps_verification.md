# Reference apps verification report

Reviewed: 12/54 rows (12/12 test, 0/42 train). All reviewed rows marked `verified=yes` as a public-source review, not a live app test.
Feature IDs added: 15; removed: 57. All IDs checked against the supplied 66-ID catalog. Original row order, source URLs, split assignments and train rows preserved.

## Method and limitations
Google Play search URLs were resolved to the individual app listings. Descriptions and selected store screenshots were inspected for each test app, supplemented by official help, iOS listings or product pages where relevant. Some core workflow components are inferred from documented functionality rather than separately demonstrated. Removed IDs include both contradicted claims and claims for which sufficient supporting evidence was not found; absence from this file is not proof a feature does not exist. Payment rails, login methods, push notification channels and regional availability are particularly difficult to establish without live testing. The Careem Food row describes the product internationally, not verified Saudi food availability. Treat the score as a public-source benchmark, not exhaustive feature ground truth.

## Per-app changes

### starbucks_sa
- App listing: https://play.google.com/store/apps/details?id=com.starbucks.sa
- Added: None
- Removed (contradicted or not sufficiently supported): phone_otp_login, mada_payment, reorder, push_notifications, favorites
- Final number of IDs: 12
- Evidence/limitations: Order ahead, store map, customization, Stars redemption and transaction history confirmed. Official pickup FAQ names Visa, Mastercard and Apple Pay, not mada specifically. Favorites and login method not conclusively established.
- Additional sources:
  - https://www.starbucks.sa/en/mobile-order-pick-up

### dr_cafe
- App listing: https://play.google.com/store/apps/details?id=com.cs.drcafe
- Added: scheduled_orders, cash_payment, order_tracking_status, referral_program
- Removed (contradicted or not sufficiently supported): phone_otp_login, order_history, push_notifications
- Final number of IDs: 18
- Evidence/limitations: Pickup/delivery, rewards, pickup times, GPS branches and referral program documented. FAQ confirms mada, Apple Pay, and cash for pickup/dine-in. Screenshot shows order confirmation and track order. Exact login method not established.
- Additional sources:
  - https://drcafestore.com/shopping/faquestions

### nana
- App listing: https://play.google.com/store/apps/details?id=com.exa.nanamarket
- Added: support_faq
- Removed (contradicted or not sufficiently supported): phone_otp_login, google_maps_view, reorder, search_filters, favorites, in_app_chat
- Final number of IDs: 17
- Evidence/limitations: Grocery catalog, search, scheduled delivery and cash confirmed. Privacy/terms support mada, Apple Pay and order tracking. Saved favorites, reorder and exact map/OTP implementation not established.
- Additional sources:
  - https://nana.sa/english/privacy
  - https://www.nana.sa/english/terms

### careem_food
- App listing: https://play.google.com/store/apps/details?id=com.careem.acma&hl=en-US&listing=food_internal_csl_20250221
- Added: order_tracking_status
- Removed (contradicted or not sufficiently supported): phone_otp_login, mada_payment, reorder, favorites, in_app_chat, push_notifications
- Final number of IDs: 19
- Evidence/limitations: Food-specific listing and help pages establish international food service, promotions, checkout and tracking. Saudi-specific listing emphasizes rides; local food availability is NOT confirmed. Scope used is Careem Food as a product, not Saudi-only. Exact mada support not established.
- Additional sources:
  - https://help.careem.com/hc/en-us/articles/4403216514835-Payment-methods
  - https://help.careem.com/hc/en-us/articles/4403216481427-Tracking-an-order
  - https://help.careem.com/hc/en-us/articles/4403216329747-How-to-place-a-food-order
  - https://www.careem.com/en-sa/

### fresha
- App listing: https://play.google.com/store/apps/details?id=com.fresha.Fresha
- Added: sms_notifications, waitlist
- Removed (contradicted or not sufficiently supported): phone_otp_login, email_login, mada_payment, apple_pay, favorites, bilingual_ar_en
- Final number of IDs: 16
- Evidence/limitations: Customer marketplace: calendar, staff choice, confirmation, cancellation and maps; business help documents online waitlist and appointment notifications. Deposit policy supported. Specific mada/Apple Pay and exact login methods not established.
- Additional sources:
  - https://www.fresha.com/help-center/knowledge-base/online-presence/102398-learn-how-clients-book-appointments-online
  - https://www.fresha.com/help-center/knowledge-base/calendar/259-set-up-and-manage-your-waitlist
  - https://www.fresha.com/for-business/features

### classpass
- App listing: https://play.google.com/store/apps/details?id=com.classpass.classpass
- Added: support_faq
- Removed (contradicted or not sufficiently supported): email_login, booking_reminders, waitlist, mada_payment
- Final number of IDs: 16
- Evidence/limitations: Official help explicitly says there is no reservation waitlist. Map, search, cancellation and referral confirmed. Credit membership, reviews, Apple Pay documented. Mada not established.
- Additional sources:
  - https://help.classpass.com/hc/en-us/articles/205095215-A-reservation-I-want-is-booked-Is-there-a-waitlist-available
  - https://help.classpass.com/hc/en-us/articles/204335689-How-do-I-make-a-reservation
  - https://help.classpass.com/hc/en-us/articles/204335739-How-do-I-cancel-a-fitness-class-or-wellness-reservation
  - https://help.classpass.com/hc/en-us/articles/205058635-Can-I-refer-friends-to-ClassPass
  - https://help.classpass.com/hc/en-us/articles/28305647100813-Which-payment-methods-are-accepted-by-ClassPass

### sanar
- App listing: https://play.google.com/store/apps/details?id=com.sanarcare.app
- Added: support_faq
- Removed (contradicted or not sufficiently supported): booking_reminders, booking_cancellation, mada_payment, apple_pay, google_maps_view, push_notifications
- Final number of IDs: 11
- Evidence/limitations: Saudi listing documents home services, doctor selection, appointments and health packages; release notes identify SMS/WhatsApp verification. No evidence of specific card rails or map UI; home visit address selection and scheduling are workflow-level mappings.
- Additional sources:
  - https://apps.apple.com/sa/app/id1473258160

### setmore
- App listing: https://play.google.com/store/apps/details?id=com.adaptavant.setmore
- Added: sms_notifications, support_faq
- Removed (contradicted or not sufficiently supported): booking_reminders
- Final number of IDs: 14
- Evidence/limitations: Business scheduling app, not a consumer marketplace. Paid plans support recurring appointments, two-way Google/Outlook sync and text reminders; customer confirmation/cancellation supported via booking page and email. Admin web dashboard is part of the product.
- Additional sources:
  - https://support.setmore.com/en/articles/4679607-setmore-premium-pro-pro-mobile
  - https://support.setmore.com/en/articles/1569167-notifications

### bayut_sa
- App listing: https://play.google.com/store/apps/details?id=com.bayut.bayutsaapp
- Added: listing_submission
- Removed (contradicted or not sufficiently supported): email_login, phone_otp_login, virtual_tour, featured_listings, mada_payment
- Final number of IDs: 14
- Evidence/limitations: Search, detailed listings, photos, alerts, favourites, Arabic and phone/WhatsApp contact confirmed. Saudi iOS release notes confirm map drawing; official Bayut Saudi tutorial confirms listing submission. Paid boosts, virtual tours and specific payment rails not conclusively established.
- Additional sources:
  - https://apps.apple.com/sa/app/bayut-ksa-real-estate/id1504036401?platform=ipad
  - https://www.youtube.com/watch?v=1HzruUArWoA

### property_finder_sa
- App listing: https://play.google.com/store/apps/details?id=ae.propertyfinder.propertyfinder
- Added: None
- Removed (contradicted or not sufficiently supported): email_login, phone_otp_login, price_alerts, featured_listings, mada_payment, virtual_tour
- Final number of IDs: 13
- Evidence/limitations: Saudi Play description and screenshots confirm filters, listing maps, saved searches, alerts, contact and bilingual UI. No Saudi-specific evidence for paid boost, price drop alerts, virtual tour or mada.
- Additional sources:
  - https://apps.apple.com/sa/app/property-finder-real-estate/id897540233

### syarah
- App listing: https://play.google.com/store/apps/details?id=app.com.syarah
- Added: None
- Removed (contradicted or not sufficiently supported): phone_otp_login, contact_owner_call, favorites, in_app_chat, push_notifications
- Final number of IDs: 10
- Evidence/limitations: Browse cars, detailed inspection, search and filters; purchase terms explicitly support mada and Apple Pay. Syarah sells cars directly, so contact with Syarah support is not the same as contacting a listing owner. Exact login and favorites not established.
- Additional sources:
  - https://syarah.com/en/terms
  - https://syarah.com/en/contact-us

### gathern
- App listing: https://play.google.com/store/apps/details?id=com.max.gathernClient
- Added: booking_confirmation, support_faq
- Removed (contradicted or not sufficiently supported): phone_otp_login, listing_map_view, in_app_chat, push_notifications
- Final number of IDs: 15
- Evidence/limitations: Rental listing search, filters, confirmed reservations, reviews and payment screenshot (mada and Apple Pay). FAQ confirms Contact Host before booking; contact channel treated as host messaging, not support chat. Separate host app not included. Official web listing confirms favourites and property-level map; not evidence of map-wide browsing.
- Additional sources:
  - https://gathern.co/en/faqs/customer
  - https://gathern.co/en/help-center
  - https://gathern.co/view/37452/unit/69882?check_in=2026-11-25&check_out=2026-11-26
