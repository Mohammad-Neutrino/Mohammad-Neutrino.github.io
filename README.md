# Mohammad Ful Hossain Seikh | Personal Academic Website

Personal academic website of **Mohammad Ful Hossain Seikh**, Postdoctoral Researcher in Particle Astrophysics at the University of Kansas.

### [Visit the live website →](https://mohammad-neutrino.github.io/)

The site presents my research, scientific software, publications, invited talks, curriculum vitae, field work, and future research notes.

## Website Structure

The main portfolio pages use custom static HTML, CSS, and JavaScript to preserve the site's visual design and lightweight structure.

Current sections include:

- Home
- Research
- Projects
- Publications
- Talks
- Notes
- CV

Quarto is used for the **Notes** workflow so longer-form posts can be written in Markdown while remaining integrated with the rest of the website.

## Source and generated sections

```text
website-source/
    data/talks.json                 # Scheduled and delivered talks
    includes/quarto-header.html    # Shared navigation and skip link
    includes/quarto-footer.html    # Shared footer, image dialog, and script
    scripts/generate_site.py       # Synchronizes shared HTML before publishing
    scripts/requirements.txt       # Python build dependencies
    scripts/test_generate_site.py  # Generator regression tests
    scripts/build_sitemap.py       # Sitemap generation after rendering
    scripts/validate_build.py       # Validates rendered pages and local links
    scripts/test_validate_build.py  # Validator regression tests
    posts/                         # Notes and article metadata
    assets/                        # Original figures and photographs
    assets/previews/               # Optimized display copies
    index.html, research.html, ... # Static portfolio pages
    styles.css, site.js            # Shared styling and behavior
    _quarto.yml                    # Notes build configuration
```

The static HTML pages remain readable and can be opened without a build. Sections bounded by `BEGIN` and `END` comments are maintained by the generator; edit their source data or shared includes instead. Page-specific content outside those regions can be edited directly. GitHub Actions regenerates these sections automatically before Quarto renders the site.

## Local Preview

For a local preview of changed shared content, install the build dependencies once (Python 3.10 or newer), then regenerate:

```bash
python3 -m pip install -r scripts/requirements.txt
python3 scripts/generate_site.py
python3 -m http.server 8001
```

Open `http://localhost:8001/` for the static portfolio. Stop the server with Ctrl+C. For the complete site, including Notes, run `quarto preview` after regeneration. The generator is not required for ordinary publishing because the deployment workflow runs it.

## Adding or updating an invited talk

Edit `data/talks.json` and add one record to the array. For example, a scheduled talk can have no title or slide yet:

```json
{
    "id": "wucap-2027-02-12",
    "status": "scheduled",
    "date": "2027-02-12",
    "event": "WUCAP Seminar",
    "institution": "Washington University in St. Louis"
}
```

This is the existing WUCAP record, not a second event. When a talk has been delivered, change its status to `delivered`, add the actual `title`, and optionally add `image` (an original file under `assets/`) and `image_alt`. Set `status` to `cancelled` for a cancelled event. Use `end_date` for a multi-day event and `date_label` for a special display date such as `Dec 1 & 3, 2026`. An optional `home_event` or `home_institution` provides a shorter homepage label.

The generator sorts upcoming talks by date and delivered talks newest first. A past scheduled event disappears from Upcoming at the next build but is never assumed to have been delivered. The homepage selects five delivered talks: the newest four and the pinned Alaska summer school. The archive retains every delivered record. Use `"pin_home": true` in a JSON record to reserve a slot; the existing Alaska record is already pinned. The homepage collage is curated separately and does not change automatically.

Image dimensions are read from the original, and existing matching `assets/previews/<image-stem>-<width>.webp` files are used when available. A new original slide works immediately without preview copies. Keep matching preview files synchronized if an original image is replaced.

## Adding a Note

Copy `posts/_template/` to a new directory, for example `posts/2027-01-radio-neutrinos/`. Update the `index.qmd` title, date, description, categories, and article content. Set `draft: false` when ready to publish. The three newest non-draft Notes are generated on the homepage from the same front matter that Quarto uses. Drafts and the template directory are excluded from the homepage selection.

## Curriculum Vitae

The CV source is maintained separately in the dedicated repository:

[github.com/Mohammad-Neutrino/CV](https://github.com/Mohammad-Neutrino/CV)

The CV workflow is automated:

```text
cv.tex
  → GitHub Actions
  → cv.pdf
  → website CV viewer
```

Updates pushed from Overleaf or Git to `cv.tex` automatically rebuild `cv.pdf`. The website then displays the latest generated PDF without requiring a manual website update.

## Deployment

The website is deployed through **GitHub Pages**.

The GitHub Actions workflow:

1. checks out the repository and installs the Python build dependencies,
2. tests the generator and synchronizes the shared HTML sections,
3. installs Quarto and renders the site into `_site`,
4. validates the Notes build, generates the sitemap, and checks published pages and local links,
5. uploads and deploys the Pages artifact.

Deployment runs automatically on pushes to the `main` branch.

Live site:

**[https://mohammad-neutrino.github.io/](https://mohammad-neutrino.github.io/)**

## License and Reuse

The website source code and layout are available under the MIT License.

Personal and scholarly content is excluded from the software license. This includes, but is not limited to:

- photographs,
- CV and biographical material,
- research descriptions,
- talk slides and screenshots,
- publication imagery,
- personal branding,
- logos and third-party media.

If you adapt the website structure or design for your own academic site, attribution to **Mohammad Ful Hossain Seikh** and a link to this repository are appreciated.

See [`LICENSE`](LICENSE) for details.
