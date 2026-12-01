# Editing the site

How to change designbycommitt.ee in the Wagtail admin. Sign in at https://designbycommitt.ee/admin/.

## Pages

| Page | Address | Page type |
|---|---|---|
| Home | `/` | Home page, **Light** design |
| Websites for comedians | `/comedy/` | Landing page: full-width sections |
| Edinburgh Fringe 2027 websites | `/edfringe/` | Landing page, for visitors from the Fringe services directory |
| Comedy venue websites | `/comedy-venue-websites/` | Landing page |
| Comedian website guide | `/comedian-website-guide/` | Landing page (text sections) |
| English-language comedy in Europe | `/english-comedy-europe/` | Landing page |
| Shopify AI agents (Agent Readiness Audit) | `/shopify-ai-agents/` | Landing page, **Light** design |
| Shopify accessibility (audit and fixes) | `/shopify-accessibility/` | Landing page, **Light** design |
| Shopify landing pages (campaign pages) | `/shopify-landing-pages/` | Landing page, **Light** design |

Open **Pages** in the left menu, then click a page title to edit it.

### Change text or images

1. Open the page. Its content is a list of **sections** under **Sections**, each named by its type and its heading
   (e.g. **Packages and prices** Packages and prices). They open folded, so the whole page fits on screen.
2. Click a section to open it and edit its fields. Each section starts with its heading, then its content.
3. Click **Preview** (top right) to check it, then **Publish**. **Save draft** keeps your changes unpublished.

The **outline** (the arrow at the top right of the editor, under the page's icons) lists every section by its
heading, with its items underneath (cards, steps, questions...). Click one to jump to it.

A section's **settings** sit behind the cog in its header: its **Anchor** and **Background**, and for some
sections a layout choice (text alignment, number of columns, where a form's introduction goes).

Every published version is kept: **History** (the clock icon) shows earlier versions, and you can compare or restore them.
Changes Claude makes from the command line appear there as **Claude (command line)**, usually as drafts for you to
review and publish. Its changes to testimonials, settings, images, users and other records are listed under
**Reports → Site history**.

### Add, move or remove a section

- **Add:** click the **+** between two sections and pick a section type.
- **Move:** drag a section by its handle, or use the up/down arrows in its header.
- **Remove:** use the bin icon in the section's header.

### Formatting text

Text that runs longer than a line is edited in a text box with a small toolbar: select words and use **B** (bold),
*I* (italic) or the link button, or the usual shortcuts (⌘B, ⌘I, ⌘K). Longer texts (FAQ answers, case study text,
points with screenshots, Text sections) also have lists, and Text sections subheadings. Links can go to a page, a
section on the page (`#quote`), an email address, a phone number or any web address.

**Headings** have one button, **B**: select the words to show in extra bold, e.g. “*What agents need* from your
store”. That is the design's emphasis in both the light and dark designs.

Short fields (button text, badges, the address in a browser frame) are single lines without formatting.

### Links to a section on the same page

Every section can be linked to as `#` plus its **anchor**, from buttons and header links. The anchor is in the
section's settings (the cog). Leave it empty and it's made from the heading: “Why work with Committee” becomes
`#why-work-with-committee`. Type one to keep it the same when the heading changes. Keep the existing anchors in place:

- Home: `grow` and `contact`
- Comedy: `fringe`, `packages`, `work`, `about`, `faq` and `quote` (header links and buttons point at them)
- Edinburgh Fringe: `dates`, `packages`, `work`, `faq` and `quote`
- Venues and Europe: `packages`, `work`, `faq` and `quote`; the guide: `include`, `cost`, `faq` and `quote`
- Shopify AI agents: `check`, `work`, `faq` and `audit`
- Shopify accessibility: `check`, `work`, `faq` and `audit`; Shopify landing pages: `what`, `work`, `faq` and `quote`

Keep page titles short and descriptive (e.g. “Websites for comedians”, not “Comedy”): they're used in breadcrumbs and
in search results.

**Prices in pounds** (“about £420”) are worked out from the euro price at the rate in **Settings → Site settings →
General → Pounds per euro**. Change the rate there and every page follows; leave it empty to hide pound prices.

## Section types

Every page, the home page included, is built from the same sections. Click **+** between two sections to add one:
the list is grouped (Opening, Text and lists, Proof, Pricing and questions, Forms, Shared) and describes each section
when you point at it.

| Section | Use it for |
|---|---|
| **Hero** | The heading at the top of the page, an introduction, one or two buttons and small print. Beside it (optional): a **screenshot** in a browser frame (with an optional phone screenshot and an “Edit show” or “Add review” editor mockup), a **sample report** (rows marked done, needs work or not started) or an **illustration** (the moped piggy, alone or riding up a revenue chart, or the detective, champion or laptop piggy) |
| **Text** | Free text with subheadings, lists and links, an optional photo beside it and an optional button. Can be centred (settings) |
| **Columns** | Short points side by side, each with a title, text, and an optional picture and link. Give the columns a **card colour** to show them as cards with a coloured top edge (e.g. /comedy/'s “Who we build for”). Optional testimonial underneath |
| **Icon grid** | Short items, each with an icon (see Icons below), a title and text, in two or three columns, with optional text under the grid |
| **Checklist with illustration** | A list beside a piggy illustration (detective, champion or laptop), on the left or right, with an optional button. Start an item with a few bold words to give it a title |
| **Points with screenshots** | Short points, each with a screenshot in a browser frame, alternating sides (e.g. the guide's “The essentials”) |
| **Numbered steps** | A process, numbered automatically, with an optional unnumbered extra step |
| **Timeline with checklist** | A dated timeline next to a checklist panel with a button |
| **Case studies** | Client projects chosen from **Snippets → Case studies**, with an optional testimonial underneath |
| **Testimonials** | Quotes from **Snippets → Testimonials**, side by side (a row to swipe through on phones) |
| **Packages and prices** | Pricing cards chosen from **Snippets → Packages**; on each page, mark one as featured and give it a badge. An optional introduction goes above the cards, or beside a single card |
| **Questions (FAQ)** | Expandable questions: **shared questions** from **Snippets → Questions**, or **one-off questions** written on the page |
| **Form** | A form from **Snippets → Forms** (see Forms below), with the introduction beside it or above it (settings) |
| **Shared section** | Any section written once under **Snippets → Shared sections** and placed on several pages |

**Backgrounds** (in each section's settings) are shown as swatches: **White** `#ffffff`, **Cream** `#faf6f0`,
**Pale blue** `#f4f8fd`, **Pale pink** `#fff7f7` and **Charcoal** `#17191b` (with white text). Card colours are
**Pink** `#ffb3b9`, **Turquoise** `#00bcb8` and **Blue** `#c1d4ee`. They're fixed so text stays readable on them.

Sections next to each other with the **same background** read as one section: the background runs on without a
break and the space between them closes up. Use it to group a heading section with the sections under it, e.g. the
home page's “Custom Landing Page Designs to Grow Your Business” and its three illustrated points, all Pale blue.

### Light and dark design

A page's **Design** field (at the top of the Content tab) picks its look: **Light** (white header, headings in the
regular weight with bold words in extra bold, the light footer: the home page and the Shopify pages) or **Dark**
(dark header and hero: the comedy pages). New pages start with the light design.

## New landing page

1. **Pages → Home → ⋯ → Add child page → Landing page.**
2. Fill in the title and add sections. On the **Promote** tab, set the **Slug** (the address, e.g. `festivals` for
   `/festivals/`), the **Title tag** and **Search description**, and optionally the **Social sharing** fields.
3. Add **Header links** for the sections you want in the top menu, and a **Header button** (usually `#quote`).
4. On the **Promote** tab, tick **Show in menus** to link the page from the site footer (search engines find pages
   through links), and fill in **Structured data** (see Search engines and AI assistants below).
5. Publish.

## Shared pieces: write once, use on any page

Anything that appears on more than one page is written once under **Snippets** and chosen by the pages. Edit it
there and every page that uses it changes, along with the structured data and `/llms.txt`.

| Snippet | Chosen in | What's shared |
|---|---|---|
| **Packages** | Packages and prices sections | Name, price, timeframe, features (see below) |
| **Case studies** | Case studies sections | Client, description line, text, colour, screenshot and its description, link to the live site |
| **Questions** | Questions (FAQ) sections | The question and its answer |
| **Testimonials** | Testimonials sections, and quote cards under case studies and columns | The quote and who said it |
| **Forms** | Form sections | The questions, their options and the error message |
| **Shared sections** | Shared section | A whole section of any type, e.g. *How it works (steps)* |
| **Icons** | Icon grid items | The icon's drawing (see Icons below) |

**Shared sections** are for sections that are the same everywhere, such as the numbered steps. Make one under
**Snippets → Shared sections → Add**: give it a name (only you see it) and build the section as you would on a page.
Then, on each page, add a **Shared section** and choose it. To change it on one page only, replace the Shared section
on that page with a normal section.

**Questions:** in an FAQ section, add a **Shared question** to use one from **Snippets → Questions**, or a
**One-off question** for something only this page needs. Each shared question shows the start of its answer in the
chooser, so two versions of the same question are easy to tell apart.

Snippets → **Usage** (on each snippet's page) lists the pages that use it.

## Forms

**Snippets → Forms.** Each form is written once and chosen in a **Form** section on any page. Edit a form and every
page that uses it changes. The words around the
form (heading, introduction, button text and thank-you message) belong to the section, so each page can have its own.

A form has:

- **Name:** shown in **Leads** and in the notification email's subject (“New lead: Comedy enquiry from …”).
- **Form ID:** used in the page's HTML and to group leads, e.g. `comedy-enquiry`. Leave it alone once the form is in
  use: earlier leads keep the ID they were sent with.
- **Fields**, in order. Each has a label, a **Field ID** (the name its answer is stored under; leave it empty and one
  is made from the label) and whether it's required:

  | Field | Notes |
  |---|---|
  | Single line | Choose what it's for (name, first name, company, phone, website...) so browsers can fill it in |
  | Email | Every form needs one required Email field, so we can reply |
  | Web address | Must be a real address; `https://` is added if the visitor leaves it out |
  | Paragraph | A text box; choose its height |
  | Checkboxes | Any number of options; *required* means at least one must be ticked. Options can start ticked |
  | Radio buttons | One choice. An option can list **package codes** (`solo, fringe`): those packages' buttons pick it |
  | Dropdown | One choice from a list |
  | Date | Earliest and latest date in days from today, and weekdays only |
  | Time | Earliest and latest time |
  | Visitor's time zone | Hidden: the visitor's browser fills it in |
  | Step | Groups the questions that follow. Form sections show all of a form's questions as one list |

  Single line, email, web address, dropdown, date and time fields can be **half width**: two in a row share it.
- **Error message:** shown when a required field is empty.

Answers that break the form's own rules (a date outside its range, a weekend, a time outside its hours, the same first
and last name) aren't refused: they're saved under **Leads → Spam**, because people filling in the form on the page
can't send them.

To make a new form, **Snippets → Forms → Add**, then add a **Form** section to a page and choose it. Leads from it
arrive under **Leads**, filtered by its name.

## Packages

**Snippets → Packages.** Each package (Solo, Fringe, Show, Venue) is written once: name, who it's for, price, whether
it's a starting price (“from €3,500”), the text after the price, the timeframe and what's included (one per line).
Change a package there and it changes on every page that shows it, in the search engines' structured data and in
`/llms.txt`.

Pages choose packages in their **Packages and prices** sections. What can differ per page is only how the card is
shown: **featured** (the dark card), a **badge**, the **button text** (defaults to “Choose Solo” etc.) and link, and,
for the whole section, **Show approximate prices in pounds**.

**Prices in written copy.** Instead of typing a price, type a placeholder with the package's **code**:

| Type | Shows |
|---|---|
| `{solo.price}` | the Solo price, e.g. €500 |
| `{solo.pounds}` | its approximate pounds, e.g. £420 (empty if Site settings has no rate) |

The same works for `fringe`, `show` and `venue`. Placeholders work anywhere: titles, title tags, search and social
descriptions, every section's text, FAQ answers, and Site settings. The admin shows the placeholder; visitors,
previews, search engines and `/llms.txt` see the price. Write the words around it yourself, e.g.
`from {venue.price} (about {venue.pounds})`. A misspelt placeholder stays visible on the page, so check the preview.

## Testimonials

**Snippets → Testimonials.** A testimonial is written once and used wherever it's chosen:

- The **quote** is used in Testimonials sections.
- The **short quote** (optional) is used in the quote cards under case studies and columns.
- The **logo** shows at 56×56 pixels. SVG works best.

## Icons

**Snippets → Icons** is the icon library: every icon the Icon grids can use, with a preview. It starts with the
site's 19 line icons.

To choose an icon, click the icon field in an Icon grid item. The chooser shows the library as a grid, the icons used
most recently first. Type in the search box to find one by name or keyword; the chooser also shows matching icons
from **the Noun Project** underneath. Click one of those and it's added to the library (with its name and creator)
and put in the field. Next time it's in the library, so it's chosen without going back to the Noun Project.

Icons always take the section's colours: whatever colours an icon had, it's drawn in the text colour, like the line
icons. Line-style Noun Project icons match the built-in ones best, so the search shows those.

You can also add an icon by hand: **Snippets → Icons → Add icon**, give it a name and paste its SVG code. Anything
in the SVG that isn't a shape (scripts, styles, text, embedded images) is removed when it's saved.

Searching the Noun Project needs the API key and secret as the `NOUN_PROJECT_KEY` and `NOUN_PROJECT_SECRET`
environment variables (on Render: the service's **Environment** page). Without them the chooser says so and shows
only the library.

## Leads (form submissions)

**Leads → Inbox** in the left menu lists form submissions, newest first.

- Filter by form, or by whether it's handled. Search by name, email or any answer.
- Open a lead to read everything the person filled in. Tick **Handled** once you've replied, and save.
- **Download** (top right) exports the list as CSV or Excel.

Each new lead is also emailed to the address in **Settings → Site settings → Lead notification email**. Reply to
that email to answer the person directly. If the email ever fails, the lead is still saved here.

**Leads → Spam** holds submissions that look like spam, each with the reason. You get no email for these, and the
sender sees the usual thank-you message. If a real lead ends up there, open it, untick **Spam** and save: it moves
back to the inbox. Reasons include sending the form within a few seconds of opening the page, HTML or lots of links
in the answers, a call time the date and time pickers wouldn't allow, and more than five sends an hour from one
address. People with JavaScript turned off also land here, so glance at the list now and then.

## Footer

The footer on every page is edited in **Settings → Site settings → Footer**:

- **Footer introduction:** the sentence or two under the logo.
- **Button:** text and link (e.g. “Get a quote” → `/comedy/#quote`). Leave either empty to hide it.
- **Footer link columns:** titled groups of links, side by side (three fit best). Add, reorder or remove columns and
  links like page sections. Links take a path (`/edfringe/`), a section (`/comedy/#faq`) or a full address.

The bottom line shows the company name and the town and country from the **Search & AI** tab. If there are no
columns, the footer lists the pages ticked **Show in menus** instead.

## Site settings

**Settings → Site settings:**

- **Company name** in the footer copyright line, and the **KvK number** and **VAT number (BTW-nummer)** in the
  footer's bottom line (also given to search engines in the structured data)
- **Pounds per euro**, the rate for approximate pound prices (empty hides them)
- **Lead notification email** for form submissions
- **Default social image** for pages without their own

The **Search & AI**, **Footer** and **Verification & llms.txt** tabs are described in their own sections.

## Search engines and AI assistants

Everything search engines and AI assistants (ChatGPT, Perplexity, Google's AI answers...) read about the site is
edited in the admin. Nothing needs a developer.

**On each page (Promote tab):**

| Field | What it does |
|---|---|
| Title tag | The blue link in Google. Under about 60 characters, most important words first |
| Search description | The text under it. About 150 characters |
| Show in menus | Links the page from the footer of every page |
| Hide from search engines | `noindex`, and leaves the page out of `/sitemap.xml` and `/llms.txt`. For drafts-in-public or thank-you pages |
| Social sharing | Title, description and image for links shared on WhatsApp, LinkedIn, X... The image's **Description** (in **Images**) becomes its alt text |
| Structured data → Service name, Who it’s for, Areas served | Describe what the page sells. Together with the page's **Packages and prices** section they tell search engines your prices |
| Structured data → Extra structured data | Optional JSON-LD for anything not generated, e.g. an `Event`. Must be a JSON object |

The page's **Questions (FAQ)** sections are marked up as FAQs automatically, and the packages in its **Packages and prices**
section as offers with prices (`from` in the price prefix makes it a minimum price).

**For the whole site (Settings → Site settings):**

- **Search & AI:** the business's name, short name, description, logo, founder, where you're based, the countries
  and regions you work in, specialities and your profiles on other sites. These appear on every page as structured
  data, and the description opens `/llms.txt`.
- **Verification & llms.txt:** the codes from Google Search Console and Bing Webmaster Tools (paste only the code
  from their meta tag), and optional extra text for `/llms.txt`.

`/llms.txt` is a short summary of the site for AI assistants, built from these settings, the pages' titles and
descriptions, and their packages. It updates itself when you publish.

To check a page's structured data, paste its address into https://validator.schema.org/ or Google's Rich Results
Test (https://search.google.com/test/rich-results).

## Things to know

- The pricing buttons (and the timeline panel's button) scroll to the quote form and select its **I'm a…** option:
  package code `solo` or `fringe` selects Performer, `show` Showrunner and `venue` Venue owner. Visitors can still change it.
- The form fields themselves (questions and options) are also in the code, so they stay in step with the
  validation and the notification emails.
- Images you upload are resized automatically; upload at least 1120 pixels wide for the hero screenshot.
