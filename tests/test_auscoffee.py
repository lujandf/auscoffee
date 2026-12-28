import io
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import find_links
import find_new_cafes as finder

HEADER = "REGISTER_NAME\tBN_NAME\tBN_STATUS\tBN_REG_DT\tBN_CANCEL_DT\tBN_STATE_NUM\tBN_STATE_OF_REG\tBN_ABN\n"


def row(name, status, day):
    return f"BUSINESS NAMES\t{name}\t{status}\t{day}\t\t\t\t11111111111\n"


def test_keeps_only_new_registered_cafes():
    lines = io.StringIO(HEADER + row("Magpie Cafe", "Registered", "01/12/2026")
                        + row("Old Cafe", "Registered", "01/12/2020")
                        + row("Closed Cafe", "Deregistered", "01/12/2026")
                        + row("Coffee Machine Repairs", "Registered", "01/12/2026"))
    assert [r["name"] for r in finder.new_cafe_names(lines, date(2026, 10, 1))] == ["Magpie Cafe"]


def test_reads_abn_without_personal_names():
    xml = b"""<Transfer><ABR><ABN status="ACT" ABNStatusFromDate="20261201">11111111111</ABN>
    <LegalEntity><IndividualName><GivenName>Private</GivenName><FamilyName>Person</FamilyName></IndividualName>
    <BusinessAddress><AddressDetails><State>VIC</State><Postcode>3056</Postcode></AddressDetails></BusinessAddress>
    </LegalEntity></ABR><ABR><ABN status="CAN">22222222222</ABN></ABR></Transfer>"""
    found = finder.abn_details(io.BytesIO(xml), {"11111111111"})
    assert found == {"11111111111": {"active": True, "state": "VIC", "postcode": "3056"}}


def test_city_for_postcode():
    assert finder.city_for("3056") == "Melbourne"
    assert finder.city_for("0800") == "Darwin"
    assert finder.city_for("3550") == "Regional"
    assert finder.city_for("") == ""


def test_reads_json_answer():
    assert find_links.parse('Found it.\n```json\n{"open": "yes"}\n```') == {"open": "yes"}
    assert find_links.parse("nothing") is None


def test_cafe_data_is_complete():
    cafes = json.loads((ROOT / "data/cafes.json").read_text("utf-8"))["cafes"]
    assert len({c["id"] for c in cafes}) == len(cafes)
    for c in cafes:
        assert c["name"] and c["city"] and c["suburb"] and c["serves"]
        assert c["source_url"].startswith("https://")
        assert c["basis"] in ("date", "report", "guide")
        assert re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", c["opened"] or c["listed"])
        for key in ("website", "instagram"):
            assert not c[key] or c[key].startswith("https://")
