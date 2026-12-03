"""Shared streaming helpers for the Grants.gov XML extract scripts."""

import csv
import json
import re
import zipfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree


PROJECT_DIR = Path(__file__).resolve().parent.parent
GRANTS_DIR = PROJECT_DIR / "grants_xml"
DATA_DIR = Path(__file__).resolve().parent / "data_results"
CFDA_PATTERN = re.compile(r"(?<!\d)\d{2}\.\d{3}(?!\d)")
RECORD_TAGS = {"OpportunitySynopsisDetail_1_0", "OpportunityForecastDetail_1_0"}


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def load_program_codes(path=None):
    input_path = path or PROJECT_DIR / "js_data" / "cfda_select.js"
    if not input_path.is_file():
        raise FileNotFoundError(f"Required program input does not exist: {input_path}")

    source = input_path.read_text(encoding="utf-8-sig").strip()
    assignment = re.match(r"^\s*var\s+cfda_select\s*=\s*", source)
    if not assignment or not source.endswith(";"):
        raise RuntimeError(
            f"Expected {input_path} to contain a var cfda_select JSON assignment."
        )

    try:
        programs = json.loads(source[assignment.end() : -1].strip())
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Could not parse program data in {input_path}: {error}") from error
    if not isinstance(programs, list):
        raise RuntimeError(f"Expected a JSON array of programs in {input_path}.")

    codes = {
        str(program.get("Code", "")).strip()
        for program in programs
        if isinstance(program, dict) and program.get("Code")
    }
    if not codes:
        raise RuntimeError(f"No program codes were found in {input_path}.")
    return codes


def record_values(record, field_name):
    return [
        "".join(child.itertext()).strip()
        for child in record
        if local_name(child.tag) == field_name
    ]


def record_value(record, field_name):
    values = record_values(record, field_name)
    return values[0] if values else ""


def record_program_codes(record, program_codes):
    found = set()
    for value in record_values(record, "CFDANumbers"):
        found.update(CFDA_PATTERN.findall(value))
    return sorted(found.intersection(program_codes))


def parse_grants_date(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%m%d%Y").date()
    except ValueError:
        return None


@contextmanager
def open_latest_xml_extract():
    archives = list(GRANTS_DIR.glob("GrantsDBExtract*.zip"))
    if not archives:
        raise FileNotFoundError(
            f"No GrantsDBExtract ZIP was found in {GRANTS_DIR}. "
            "Download the current Grants.gov XML extract ZIP there first."
        )
    source_zip = max(archives, key=lambda path: path.stat().st_mtime)

    with zipfile.ZipFile(source_zip) as archive:
        members = [
            name
            for name in archive.namelist()
            if name.lower().endswith(".xml") and not name.endswith("/")
        ]
        if len(members) != 1:
            raise RuntimeError(
                "Expected exactly one XML file inside the Grants.gov ZIP; "
                f"found {len(members)}: {members}"
            )
        xml_member = members[0]
        print(f"Reading {source_zip.name} -> {xml_member}", flush=True)
        with archive.open(xml_member) as xml_stream:
            yield xml_stream


def iter_opportunity_records(xml_stream):
    """Yield synopsis and forecast elements one at a time from the XML stream."""
    root = None
    for event, element in ElementTree.iterparse(xml_stream, events=("start", "end")):
        if event == "start":
            if root is None:
                root = element
            continue

        if local_name(element.tag) not in RECORD_TAGS:
            continue

        yield local_name(element.tag), element
        if root is not None:
            root.remove(element)
        element.clear()


def write_candidate(rows, csv_path, js_path, variable_name, fields):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.parent.mkdir(parents=True, exist_ok=True)
    csv_temp = csv_path.with_suffix(csv_path.suffix + ".tmp")
    js_temp = js_path.with_suffix(js_path.suffix + ".tmp")

    with csv_temp.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    with js_temp.open("w", encoding="utf-8") as output:
        output.write(f"var {variable_name} = ")
        json.dump(rows, output, ensure_ascii=False, indent=4)
        output.write(";\n")

    csv_temp.replace(csv_path)
    js_temp.replace(js_path)
