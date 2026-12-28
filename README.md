# auscoffee

**A guide to newly opened cafes in Australia, for people who like to try them first
and support a new local business.**

![The dashboard, with a cafe stamp card and city filters](docs/preview.png)

Browse by city, search by suburb or food, and open each cafe's website, Instagram or
directions. Tap "I've been" to stamp your loyalty card. Your stamps and saved cafes
stay in your own browser.

Concept and direction by [Luján De Felice](https://github.com/lujandf). Built with Claude.

## The problem

New cafes are hardest to find when they most need customers. Business registers know
about them first, but a registration doesn't mean the doors are open. Food media knows
which are open, but the information is scattered. This project joins the two.

## How a cafe gets listed

1. **Find a lead.** `scripts/find_new_cafes.py` reads two official open datasets: ASIC
   Business Names for new cafe-like names, and the ABN Bulk Extract for active ABNs and
   postcodes.
2. **Check it.** `scripts/find_links.py` looks for a website, social accounts and proof
   that customers can visit. It needs an `ANTHROPIC_API_KEY`.
3. **Review it.** A person confirms the cafe and adds it to `data/cafes.json`.

A weekly GitHub Action runs steps 1 and 2 and opens a pull request with the leads.

## Where the data stands

- **Updated 28 December 2026:** 90 cafes in seven capital cities and regional South Australia.
- **Source:** published opening reports, linked on every card. No visits or calls were made.
- **Website or Instagram:** found for 61 of the 90.
- **ABNs are not checked yet.** data.gov.au is offline until 4 January 2027. The importer
  passes its tests on sample data but has not run on the real files.
- **Gaps:** Darwin has no listings. Sydney has far fewer than its size suggests.
- **Dates:** "Opened" means the report gave a date. "Listed as new" means it did not.

## Privacy

The ABN register includes the legal names of sole traders. The importer never reads or
saves them, only business names.

## Run it

```bash
python -m http.server            # then open http://localhost:8000
python scripts/find_new_cafes.py --days 90
python -m pytest
```

To publish it, go to **Settings > Pages**, choose **Deploy from a branch**, then `main`
and `/ (root)`.

## Data credits

ASIC Business Names and ABN Bulk Extract, Australian Government, licensed under
[Creative Commons Attribution 3.0 Australia](https://creativecommons.org/licenses/by/3.0/au/).
