# Malandula Enterprise and General Supplies

A modern, responsive Django e-commerce website for **Malandula Enterprise and General Supplies**, a Malawian business selling pure natural honey, honeycomb, beeswax and beekeeping equipment.

**Location:** Dwangwa Trading Centre, Nkhotakota District, Malawi
**Owner:** Yasin Rasheed Malandula
**Phone / WhatsApp:** 0999 324 743
**Currency:** Malawi Kwacha (MWK / MK)

---

## Features

- **Homepage** with hero, trust strip, about, featured products, services, why-choose-us, gallery, call-to-action and contact sections
- **Shop** with category filtering, keyword search, sorting and pagination
- **Product detail** pages with quantity picker, stock status, related products and "Buy Now"
- **Session-based cart** (no login required) with quantity updates and removal
- **Checkout** with delivery details and payment-method selection (cash on delivery, Airtel Money, TNM Mpamba)
- **Order confirmation** page with a unique order reference
- **Contact form** that stores enquiries in the database
- **Premium admin dashboard** with a fixed dark-green sidebar, live Chart.js analytics, pastel KPI cards, inventory health, best sellers, recent orders, customer activity and business performance
- **Video management system** with categories, uploaded videos, YouTube links, featured videos, search, a custom HTML5 player and a `LEARN WITH MALANDULA` homepage section
- **Beekeeping Learning Centre** with articles, step-by-step tutorials, educational videos, honey harvesting and equipment guides, category pages and FAQs — all written and maintained in Django admin
- **Learning Materials and Tutorials** with PDFs, written notes, step-by-step guides, supporting photographs, related videos, search, filters and publication controls; drafts are never visible publicly
- **Training Programmes and Sessions** with four training types, four session statuses, capacity limits, booking deadlines and admin-controlled dates
- **Guest training bookings** with a unique reference, transaction-locked seat checks, duplicate protection, status lookup by reference and phone number, and private participant data kept out of public pages
- **Website-first booking notifications** with an explicit email opt-in; email records report the actual send result and no delivery is claimed without a configured service
- **LEARNING MANAGEMENT** admin section with live learning statistics, booking approvals, reports, exports and a notification centre in the existing dashboard shell
- **Business Activities & Photo Gallery** with admin-uploaded photos, seven activity categories, search, sorting, a responsive masonry layout, lightbox viewing and selected photos on the homepage
- **Django admin** for managing categories, products, orders, messages, videos, learning content and gallery photos
- **Responsive design** built with Bootstrap 5, custom CSS and Font Awesome
- **Scroll-reveal animations**, sticky navbar, back-to-top button and floating WhatsApp button
- Accessible markup with skip link, ARIA labels, keyboard-friendly forms and reduced-motion support
- SEO metadata, canonical URLs, Open Graph tags, XML sitemap, `robots.txt` and structured data
- Responsive WebP image variants, lazy loading and deferred scripts for a faster mobile experience

## Colour Palette

| Colour | Hex |
| --- | --- |
| Forest Green | `#164B28` |
| Dark Brown | `#542B12` |
| Honey Gold | `#F5A900` |
| Warm Cream | `#FFF4DB` |
| White | `#FFFFFF` |
| Admin Sidebar Green | `#064B3A` |
| Admin Primary Green | `#168B50` |
| Admin Light Background | `#F7F8FA` |
| Admin Purple Card | `#F0E7FF` |
| Admin Blue Card | `#E3F3FF` |
| Admin Orange Card | `#FFF0E5` |
| Admin Grey Card | `#EEEEEE` |
| Admin Dark Text | `#252525` |

---

## Tech Stack

- Python 3 / Django 6
- SQLite (local development) / PostgreSQL via `DATABASE_URL` (production)
- HTML5, CSS3, JavaScript
- Bootstrap 5.3
- Font Awesome 6
- Chart.js 4 (interactive sales and order-status charts)
- Google Fonts (Playfair Display + Plus Jakarta Sans)
- Pillow (image handling)

---

## Getting Started

The project already includes a virtual environment in `daud/`. If you are using it, activate it first:

```powershell
.\daud\Scripts\Activate.ps1
```

Otherwise create and activate a new environment:

```powershell
python -m venv daud
.\daud\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 1. Apply migrations

```powershell
python manage.py migrate
```

### 2. Load starter products

The `seed_store` command is idempotent — it creates the three categories and ten products, and safely updates them if run again.

```powershell
python manage.py seed_store
```

### 3. Load learning categories

The `seed_learning` command is idempotent. It creates the eight standard Learning Centre topics without adding any article or FAQ content, so nothing is invented for you.

```powershell
python manage.py seed_learning
```

### 4. Load gallery categories

The `seed_gallery` command is idempotent. It creates the seven standard Business Activities categories without adding any photos, so no images or descriptions are invented for you.

```powershell
python manage.py seed_gallery
```

### 5. Optimise uploaded images

New uploads are resized and given responsive WebP variants automatically. To process images that already exist, run:

```powershell
python manage.py optimize_images
```

Add `--force` to recompress every image, or `--static` to also recompress the JPEG files in `static/images/`. GIFs are left untouched so animations are preserved.

### 6. Create an admin account

```powershell
python manage.py createsuperuser
```

Then sign in at <http://127.0.0.1:8000/admin/> to manage products, stock, orders, contact messages, videos, learning content and gallery photos.

### 7. Run the development server

```powershell
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

---

## Project Structure

```
e-commence/
├── daud/                     # Virtual environment
├── media/
│   ├── products/             # Product photos
│   ├── videos/               # Uploaded video files and thumbnails
│   ├── learning/images/      # Article and tutorial cover images uploaded in admin
│   ├── learning/documents/   # Downloadable PDFs and learning resources
│   ├── learning/tutorials/photos/ # Supporting tutorial photographs
│   ├── learning/programmes/  # Training programme images
│   └── gallery/photos/       # Business activity photos uploaded in admin
├── static/
│   ├── css/
│   │   ├── style.css         # Design system, navbar, footer, buttons
│   │   ├── home.css          # Homepage sections
│   │   ├── shop.css          # Shop, product, cart, checkout
│   │   ├── pages.css         # About, services, contact
│   │   ├── videos.css        # Video gallery, homepage section and player
│   │   ├── learning.css      # Learning Centre portal and responsive styles
│   │   ├── gallery.css       # Masonry gallery, photo cards and lightbox
│   │   ├── admin-dashboard.css # Fixed sidebar, KPI cards, charts and responsive admin shell
│   │   └── responsive.css    # Breakpoints and mobile refinements
│   ├── images/               # Hero, about, CTA, logo, gallery
│   └── js/
│       ├── main.js           # Navbar, reveal animations, quantity steppers
│       ├── admin-dashboard.js # Sidebar collapse, Chart.js charts and filters
│       ├── video-player.js   # MP4 controls and click-to-load YouTube embeds
│       ├── learning-booking.js # Programme-to-session filtering on the booking form
│       └── gallery.js        # Photo lightbox, navigation and keyboard controls
├── store/
│   ├── management/commands/optimize_images.py
│   ├── management/commands/seed_store.py
│   ├── admin.py
│   ├── cart.py               # Session cart
│   ├── context_processors.py # Cart counts and admin sidebar/topbar context
│   ├── dashboard_data.py     # Live dashboard queries and chart payloads
│   ├── dashboard_views.py    # Staff-only dashboard pages, search and CSV exports
│   ├── forms.py
│   ├── models.py
│   ├── test_dashboard.py     # Dashboard page, permission, data and export tests
│   ├── urls.py
│   └── views.py
├── templates/
│   ├── base.html
│   ├── admin/
│   │   ├── dashboard_base.html # Shared admin shell (Bootstrap, Font Awesome, Chart.js)
│   │   ├── dashboard.html   # Main dashboard cards, charts and tables
│   │   ├── index.html       # Admin home override that renders the dashboard
│   │   ├── sales_overview.html
│   │   ├── inventory.html
│   │   ├── customers.html
│   │   ├── reports.html
│   │   ├── settings.html
│   │   ├── search_results.html
│   │   └── includes/        # Sidebar, topbar, stat cards and status badges
│   ├── robots.txt            # Dynamic robots policy with the sitemap URL
│   ├── store/                # Page templates and partials
│   ├── videos/               # Video pages, cards and player partials
│   ├── learning/             # Learning portal, materials, tutorials, programmes, bookings and FAQ pages
│   └── gallery/              # Gallery page, photo card, pagination and lightbox partials
├── learning/                 # Learning app: models, forms, notifications, dashboard views, admin, views, URLs, seed command, tests
├── videos/                   # Video app: models, admin, views, URLs, tests
├── gallery/                  # Gallery app: models, admin, views, URLs, seed command, tests
├── victory/                  # Project settings, URLs, SEO context, sitemap and image helpers
├── db.sqlite3
├── manage.py
└── requirements.txt
```

---

## Key URLs

| Page | URL |
| --- | --- |
| Home | `/` |
| Shop | `/shop/` |
| Product detail | `/product/<slug>/` |
| Cart | `/cart/` |
| Checkout | `/checkout/` |
| Order confirmation | `/order/success/` |
| About | `/about/` |
| Services | `/services/` |
| Contact | `/contact/` |
| Videos home / search | `/videos/` and `/videos/?q=<term>` |
| Video categories | `/videos/categories/` |
| Video category | `/videos/category/<slug>/` |
| Video detail | `/videos/<slug>/` |
| Learning Centre home | `/learning/` |
| Learning materials / search | `/learning/materials/` and `/learning/materials/?q=<term>` |
| All articles / search | `/learning/articles/` and `/learning/articles/?q=<term>` |
| Step-by-step tutorials | `/learning/tutorials/` |
| Training programmes | `/learning/programmes/` |
| Training programme detail | `/learning/programme/<slug>/` |
| Training sessions | `/learning/sessions/` |
| Book a learning session | `/learning/book/` |
| Booking confirmation | `/learning/booking/<reference>/` |
| Check booking status | `/learning/my-bookings/` |
| Learning category | `/learning/category/<slug>/` |
| Article or guide detail | `/learning/article/<slug>/` |
| Frequently asked questions | `/learning/faq/` |
| Business activities gallery | `/gallery/` and `/gallery/?q=<term>` |
| Gallery category | `/gallery/category/<slug>/` |
| XML sitemap | `/sitemap.xml` |
| Robots policy | `/robots.txt` |
| Admin dashboard | `/admin/` |
| Sales overview | `/admin/sales-overview/` |
| Inventory management | `/admin/inventory/` |
| Customers | `/admin/customers/` |
| Reports and analytics | `/admin/reports/` |
| Settings | `/admin/settings/` |
| Dashboard search | `/admin/search/?q=<term>` |
| Orders CSV export | `/admin/export/orders/` |
| Products CSV export | `/admin/export/products/` |
| Learning overview | `/admin/learning/` |
| Booking management | `/admin/learning/bookings/` |
| Bookings CSV export | `/admin/learning/bookings/export/` |
| Learning notifications | `/admin/learning/notifications/` |
| Learning reports | `/admin/learning/reports/` |

---

## Admin Dashboard

Sign in at <http://127.0.0.1:8000/admin/>. The admin home page is a custom dashboard with a fixed dark-green sidebar, a white top bar and responsive cards. Every figure and chart is calculated from live SQLite records — orders, order items, products, users and messages. No sample or hard-coded sales data is used.

The dashboard includes:

- Four pastel KPI cards: total sales (MK), orders today, low-stock items and total customers
- An interactive Chart.js sales line chart with **Today**, **Last 7 days**, **Last 30 days** and **Last 12 months** filters
- Inventory status (in stock, low stock, out of stock) with a **Manage inventory** button
- Top-selling products ranked by real order-item quantities, with images, stock and sales value
- Recent orders with coloured status badges and direct links to each order
- An order-status doughnut chart with **All time**, **Today** and **This month** filters
- Customer activity, recent registrations and a business-performance panel (products, orders, monthly revenue, best seller and honey units sold)
- A **Needs attention** area for pending orders, unread messages and low stock
- A collapsible **Manage everything** section containing the standard Django admin model links

Custom staff-only pages are available for **Sales overview**, **Inventory management**, **Customers**, **Reports and analytics**, **Settings** and dashboard search. Orders, products, categories, videos, gallery photos, messages and users continue to be edited through the standard Django admin forms linked from the sidebar.

A collapsible **Learning management** group in the sidebar contains eight shortcuts: **Learning overview**, **Learning materials**, **Tutorials**, **Video tutorials**, **Training programmes**, **Training sessions**, **Booking management** (with a live pending badge) and **Learning reports**. The learning overview shows live figures for materials, tutorials, programmes, upcoming sessions, total bookings, pending bookings, confirmed participants and completed sessions, plus upcoming sessions, recent bookings and featured programmes. Learning reports chart bookings by month and status, rank programmes by popularity and show seat availability for upcoming sessions.

The sidebar can be collapsed on desktop (the choice is remembered in `localStorage`) and becomes an off-canvas drawer on tablets and phones. Tables scroll horizontally inside their cards when needed, and Chart.js charts resize with the viewport. Chart.js, Bootstrap and Font Awesome are loaded from CDNs; if Chart.js is unavailable offline, the chart areas show a clear fallback while the live totals remain visible.

Three CSV exports are available to staff:

- `/admin/export/orders/` — order reference, date, customer, payment, status, total and item summary
- `/admin/export/products/` — product, category, price, stock, visibility and unit
- `/admin/learning/bookings/export/` — booking reference, participant details, programme, session, date, participants, training type, location and status

All custom dashboard views use `@staff_member_required`; anonymous users and non-staff customers are redirected to the admin login page. The dashboard is read-only apart from booking status changes and the exports — everything else is edited through the usual admin forms.

---

## Managing Products

1. Go to **Admin → Products**.
2. Set the **category**, **name**, **price**, **unit**, **stock** and **description**.
3. Upload a product photo; it is saved under `media/products/`.
4. Tick **Is featured** to show the product on the homepage.
5. Untick **Is active** to hide a product from the shop without deleting it.

Products without an uploaded image automatically fall back to `static/images/product-placeholder.jpg`.

---

## Managing Videos

1. Go to **Admin → Videos → Video categories** and add topics such as *Beekeeping Basics* or *Honey Production*.
2. Go to **Admin → Videos → Videos** and choose **Add video**.
3. Enter the **title**, **description**, **category**, optional **duration** and an optional **thumbnail**.
4. Provide a video source in one of two ways:
   - Upload an **MP4, M4V, WEBM or MOV** file (maximum **150 MB**), stored under `media/videos/`.
   - Paste a **YouTube link** (watch, short, embed or `youtu.be` URL) or a direct HTTPS link to a video file.
5. Tick **Featured** to show the video in the `LEARN WITH MALANDULA` homepage section and the featured strip on the videos homepage. A maximum of three featured videos are shown at a time.
6. Tick **Is published** to make the video public. Untick it to hide the video without deleting it. The admin list also offers **Publish selected videos** and **Unpublish selected videos** actions.

Public visitors only ever see published videos. Thumbnails are limited to **5 MB** and must be **JPG, PNG, WEBP or GIF**; videos without one use the existing hero image. YouTube embeds use `youtube-nocookie.com` and are not loaded until the visitor clicks play. Uploaded videos start paused, with a visible poster, play/pause, volume, progress and full-screen controls.

The videos homepage shows nine videos per page with search and sorting. Search results hide the featured strip so that only matching videos are shown.

Run the full test suite with:

```powershell
python manage.py test
```

---

## Managing the Learning Centre

The Learning Centre uses the eight categories created by `python manage.py seed_learning`. Run that command once after applying migrations; it is safe to run again and only creates topics — it never adds articles or answers.

1. Go to **Admin → Learning Centre → Learning categories** to rename, describe, reorder or add topics.
2. Go to **Admin → Learning Centre → Articles** and choose **Add article**.
3. Enter the **title**, **category**, **format** (Article, Step-by-step tutorial or Guide), **summary** and **body**.
4. Use the inline **Tutorial steps** editor to add ordered steps when the content is a tutorial.
5. Optionally upload a **cover image** (JPG, PNG, WEBP or GIF, maximum **5 MB**) and/or attach a video managed in the Videos app. Only **published** videos appear on the live article page.
6. Tick **Featured** to highlight the article on the Learning Centre homepage. Tick **Is published** to make it public; untick it to keep a draft hidden without deleting it. The admin list also provides **Publish selected articles** and **Unpublish selected articles** actions.
7. Use **Admin → Learning Centre → FAQs** to add, edit, publish/unpublish and delete questions and answers.

All educational wording — including honey harvesting, hive management, equipment and sustainability guidance — must be supplied and reviewed by an administrator. No technical agricultural content is shipped with the project. The seeded categories are names only and do not imply any technical instructions. Keep content accurate and editable through admin rather than editing templates or source code.

Public visitors never see unpublished articles, unpublished FAQs or unpublished attached videos. Article lists show nine items per page with search and sorting, and the Learning Centre is linked from both the main navigation and the footer.

### Learning materials and tutorials

- **Admin → Learning management → Learning materials** manages PDFs, written notes, guides, educational articles and downloadable resources. **Admin → Learning management → Tutorials** manages step-by-step tutorials. Both screens reuse the same `Article` table through separate admin views, so there is no duplicate content.
- Materials and tutorials share the **title**, **category**, **format**, **summary**, **body**, **cover image**, **difficulty**, **duration**, **featured** and **is published** fields. A tutorial's format is set automatically.
- Use the inline **Tutorial steps** editor to add re-orderable numbered steps, and **Tutorial photographs** for supporting images. Attach published videos from the Videos app through **Related videos**; draft videos are never rendered publicly.
- Optional downloadable resources are uploaded to the **Document** field (PDF or an approved format, maximum **15 MB**) and are only downloadable while the material is published. Cover images and tutorial photographs are limited to **5 MB**.
- Public visitors can search and filter by category and difficulty. Unpublished materials and tutorials never appear in listings, search results or the sitemap.

---

## Managing Training and Bookings

1. Go to **Admin → Learning Centre → Training programmes** and choose **Add training programme**.
2. Enter the **name**, **category**, **description**, **learning objectives** (one per line), **duration**, **training type**, optional **requirements**, **location** and an optional **programme image**. Choose from physical training, online training, practical field training and workshop. Tick **Featured** to highlight it and **Is published** to make it public.
3. Go to **Admin → Learning Centre → Training sessions** and add dated sessions for that programme. Set the **title**, **date**, **start/end time**, **location**, **capacity**, optional **booking deadline** and **status** (scheduled, fully booked, completed or cancelled). The status moves automatically between *Scheduled* and *Fully Booked* as seats fill.
4. Visitors browse **Training programmes** and **Training sessions**, then use **Book a learning session** without creating an account. The form collects full name, phone, optional email, programme, preferred date/time, number of participants, training type, preferred location and additional information. The programme choice filters the available sessions.
5. Each successful booking gets a unique reference such as `MLD-20261128-ABC234`. Visitors can review it on the confirmation page or check status with their **reference and phone number**. Public pages show only booking and session details — never the participant's name, phone or email.
6. Staff review, approve, reject, cancel or mark bookings as attended from **Admin → Learning management → Booking management**. Website notices are saved for every status change. Session date/time/venue edits notify all active participants.
7. **Admin → Learning Centre → Learning settings** controls whether new bookings need approval, whether approaching-session notices are created and how many days ahead they appear. Contact guidance entered there appears on confirmation pages.

Seat checks run inside a database transaction with a row lock, so two visitors cannot take the last place at the same time. Cancelled or completed sessions, past dates, expired deadlines, over-capacity requests and duplicate submissions from the same phone number within 30 minutes are all rejected. Groups larger than 50 participants are asked to contact the business directly.

### Notifications and email

A website notice is always saved for every booking event and can be found with the booking reference and phone number. Email is **off by default** and is only attempted when `EMAIL_NOTIFICATIONS_ENABLED` is set in deployment settings **and** an administrator enables email notifications in **Learning settings** with a real email backend configured. Until then, the site does not claim any email or message was delivered. Each email notice records the actual send result.

For large MP4 training videos, use an external host and paste the link into the Videos app rather than uploading a large file to the site.

---

## Managing the Business Activities Gallery

The gallery uses the seven categories created by `python manage.py seed_gallery`: Beekeeping activities, Honey harvesting, Honey processing, Beekeeping training, Beehive installation, Community activities and Business events. Run that command once after applying migrations; it is safe to run again and only creates categories — it never adds photos or descriptions.

1. Go to **Admin → Photo Gallery → Gallery categories** to rename, describe, reorder or add activity categories.
2. Go to **Admin → Photo Gallery → Gallery photos** and choose **Add gallery photo**.
3. Enter the **title**, **category** and optional **description**. The description appears under the photo and inside the lightbox.
4. Upload a **JPG, PNG, WEBP or GIF** image (maximum **10 MB**). It is saved under `media/gallery/photos/`.
5. Tick **Is published** to make the photo public. Untick it to hide the photo without deleting it.
6. Tick **Show on homepage** to feature the photo in the homepage gallery section. Only published photos are shown there. The admin list also provides **Publish selected photos**, **Unpublish selected photos**, **Show selected photos on homepage** and **Remove selected photos from homepage** actions.
7. Use **Order** to arrange photos in the **Gallery order** sort option. The default **Newest first** option sorts by upload time.

Public visitors see only published photos. The gallery uses a responsive masonry layout (three, two or one column), category filters, keyword search and 12 photos per page. Clicking a photo opens a keyboard-accessible lightbox with previous/next navigation; Escape and the backdrop close it. Gallery and homepage photos use the same lightbox. No gallery photos are shipped with the project — upload real Malandula Enterprise images in admin and review every title and description before publishing.

---

## SEO, Accessibility and Performance

### Search visibility

- Every public page has a unique title, meta description, canonical URL and Open Graph/Twitter metadata.
- `/sitemap.xml` lists indexable pages, products, published videos, articles, published training programmes and content categories. `/robots.txt` allows public pages, blocks admin/cart/checkout/search URLs and points to the sitemap.
- Cart, checkout, order-confirmation and booking confirmation/status pages use `noindex, nofollow`, so private reference lookups are not indexed.
- Structured data is included for the business (`WebSite` and `LocalBusiness`), products (`Product`), videos (`VideoObject`), articles (`Article`) and FAQs (`FAQPage`). Prices always use `MWK`.
- Existing slugs and URLs were kept; metadata and discovery files were added without changing routes.

### Images and loading performance

- Uploaded product, video, article, tutorial photograph, training programme and gallery images are resized to a maximum of **1800 px** and recompressed on save. WebP variants are generated at **480**, **800** and **1200 px** where the source is large enough; GIFs are never flattened.
- Pages use `srcset`, `sizes`, intrinsic `width`/`height`, `loading="lazy"` and `decoding="async"`. The main product image is preloaded with `fetchpriority="high"` to keep the shop fast. Programme cards and tutorial photographs use descriptive alternative text and attractive placeholders when no image is uploaded.
- Run `python manage.py optimize_images` after replacing images directly on disk. Use `--force` to recompress everything or `--static` to compress bundled JPEGs. The command also processes tutorial photographs and programme images.
- Page-specific CSS is loaded only where needed, while shared gallery styles stay global because the lightbox is available on every page. All scripts use `defer`. Learning pages load `learning.css` and the small booking filter script only when needed.
- Shop, videos, articles, learning materials, tutorials and gallery listings are paginated. The homepage hero image is preloaded, MP4 files only fetch metadata until played, and YouTube iframes are created only after the visitor presses play, so no large video loads automatically. Videos never autoplay with sound.

### Accessibility

- Navigation and breadcrumbs expose the current page with `aria-current`; category filters use an explicit group label.
- Contact and checkout forms include an error summary that receives focus, per-field errors linked with `aria-describedby`/`aria-invalid`, visible hints, proper labels and a `fieldset`/`legend` for payment options.
- Images have descriptive alternative text, decorative icons are hidden from assistive technology, and invented star-rating labels were removed.
- Form labels, hints, errors and placeholders use higher-contrast colours and more readable sizes. The gallery lightbox remains keyboard operable and reduced-motion preferences are respected.

---

## Notes on Payments and Delivery

Checkout records the customer's preferred payment method, but **no online payment gateway is connected**. Orders are confirmed by phone or WhatsApp using the reference shown on the confirmation page. This matches how the business currently operates.

Delivery and bulk-order arrangements are handled directly with the customer. Update the copy on the **Services** and **Contact** pages if these policies change.

---

## Image Credits

Photographs are sourced from [Pexels](https://www.pexels.com/) and are used under the free Pexels licence. They are stored locally in `static/images/` and `media/products/` so the site does not depend on external image hosting. Business activity gallery photographs are uploaded by the administrator and stored in `media/gallery/photos/`. The logo mark and honeycomb pattern are original SVG assets created for this project.

If you replace the photographs with your own product photography, keep the same file names or update the `image` field on each product in the admin.

---

## Before Going Live

- Set `DEBUG=False` as an environment variable (it defaults to `False` on Render)
- Set `SECRET_KEY` as an environment variable (never commit it)
- Set `DATABASE_URL` to your PostgreSQL URL (`postgres://` or `postgresql://`); SQLite is local-only
- Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` to your domain (Render values are derived automatically)
- Run `python manage.py collectstatic` and `python manage.py migrate`
- Run `python manage.py optimize_images --force --static` after final image replacements
- Verify `/sitemap.xml` and `/robots.txt` on the production domain
- Serve media and static files through your web server or a CDN
- Use a production database (PostgreSQL is recommended) for higher traffic
- Configure a real email backend with the `EMAIL_*` environment variables and set `EMAIL_NOTIFICATIONS_ENABLED=True` only if you want training emails; otherwise leave email notices off in **Learning settings**
- Review **Learning settings** for booking approval and approaching-session notices before accepting bookings
- Add HTTPS and secure-cookie settings
