"""
Find newly registered cafe names in official Australian open data.

    python scripts/find_new_cafes.py --days 90

1. ASIC Business Names: names registered in the last N days that sound like a cafe.
2. ABN Bulk Extract: confirms the ABN is active and adds state and postcode.

Results go to data/candidates.csv. A registration is a lead, not proof that a cafe
has opened, so nothing here is added to the dashboard automatically.

Only business names are kept. The ABN file also holds the legal names of sole
traders, and this script never reads or saves them.
"""

import argparse
import csv
import io
import json
import re
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://data.gov.au/data/api/3/action/package_show?id="
AGENT = {"User-Agent": "auscoffee/1.0 (+https://github.com/lujandf/auscoffee)"}

CAFE = re.compile(
    r"\b(cafe|café|caffe|caffè|coffee|espresso|roasters?|roastery|brew bar|bakehouse|patisserie|matcha)\b", re.I
)
NOT_CAFE = re.compile(
    r"\b(machines?|repairs?|equipment|wholesale|import\w*|export\w*|vending|consult\w*|suppl(y|ies)|distribut\w*|"
    r"catering|mobile|cart|van|truck|academy|training|accounting|cleaning|podcast|tables?|mugs?)\b", re.I
)

# Approximate metro postcode ranges.
CITIES = {
    "Sydney": [(1000, 2249), (2555, 2574), (2740, 2786)],
    "Melbourne": [(3000, 3207), (3335, 3341), (3427, 3429), (3750, 3810), (3910, 3944), (3975, 3978)],
    "Brisbane": [(4000, 4209), (4300, 4306), (4500, 4512)],
    "Perth": [(6000, 6199)],
    "Adelaide": [(5000, 5199)],
    "Canberra": [(2600, 2618), (2900, 2914)],
    "Hobart": [(7000, 7019), (7050, 7055)],
    "Darwin": [(800, 832)],
}


def city_for(postcode):
    if not str(postcode).isdigit():
        return ""
    n = int(postcode)
    return next((c for c, ranges in CITIES.items() if any(a <= n <= b for a, b in ranges)), "Regional")


def is_cafe_name(name):
    return bool(CAFE.search(name)) and not NOT_CAFE.search(name)


def new_cafe_names(lines, since):
    """Yield newly registered cafe names from the tab-separated ASIC file."""
    for row in csv.DictReader(lines, delimiter="\t"):
        if (row.get("BN_STATUS") or "").strip().lower() != "registered":
            continue
        name = (row.get("BN_NAME") or "").strip()
        try:
            registered = datetime.strptime((row.get("BN_REG_DT") or "").strip(), "%d/%m/%Y").date()
        except ValueError:
            continue
        if registered >= since and is_cafe_name(name):
            yield {
                "name": name,
                "abn": re.sub(r"\D", "", row.get("BN_ABN") or ""),
                "registered": registered.isoformat(),
            }


def abn_details(stream, wanted):
    """Read status, state and postcode for the wanted ABNs from one ABN XML file."""
    found = {}
    context = ET.iterparse(stream, events=("start", "end"))
    _, root = next(context)
    for event, element in context:
        if event != "end" or element.tag != "ABR":
            continue
        abn = element.find("ABN")
        if abn is not None and abn.text in wanted:
            found[abn.text] = {
                "active": abn.get("status") == "ACT",
                "state": element.findtext(".//AddressDetails/State", ""),
                "postcode": element.findtext(".//AddressDetails/Postcode", ""),
            }
        root.clear()
    return found


def open_url(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120)


def resources(dataset, wanted_format):
    with open_url(API + dataset) as response:
        items = json.load(response)["result"]["resources"]
    return [r["url"] for r in items if r["format"].upper().strip(".") == wanted_format]


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=90)
    args = parser.parse_args()
    since = date.today() - timedelta(days=args.days)

    try:
        csv_url = resources("asic-business-names", "CSV")[0]
        zip_urls = resources("abn-bulk-extract", "ZIP")
    except urllib.error.HTTPError as error:
        if error.code == 503:
            print("data.gov.au is offline. Nothing was changed. Try again later.")
            return
        raise

    with open_url(csv_url) as response:
        leads = list(new_cafe_names(io.TextIOWrapper(response, "utf-8-sig", errors="replace"), since))
    print(f"{len(leads)} cafe-like names registered since {since}.")

    wanted = {lead["abn"] for lead in leads if lead["abn"]}
    details = {}
    for url in zip_urls:
        with tempfile.TemporaryFile() as temp:
            with open_url(url) as response:
                while chunk := response.read(1 << 20):
                    temp.write(chunk)
            with zipfile.ZipFile(temp) as archive:
                for member in archive.namelist():
                    if member.lower().endswith(".xml"):
                        with archive.open(member) as stream:
                            details.update(abn_details(stream, wanted))

    listed = {norm(c["name"]): c["id"] for c in json.loads((ROOT / "data/cafes.json").read_text("utf-8"))["cafes"]}
    rows = []
    for lead in leads:
        info = details.get(lead["abn"])
        if not info or not info["active"]:
            continue
        rows.append({
            **lead, "state": info["state"], "postcode": info["postcode"],
            "city": city_for(info["postcode"]), "already_listed_as": listed.get(norm(lead["name"]), ""),
        })
    rows.sort(key=lambda r: (r["city"], r["registered"]), reverse=True)

    with open(ROOT / "data/candidates.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, ["name", "abn", "registered", "state", "postcode", "city", "already_listed_as"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} active leads to data/candidates.csv.")


if __name__ == "__main__":
    sys.exit(main())
