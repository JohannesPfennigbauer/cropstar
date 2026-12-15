"""`cropstar-api verify-reference`: check a Farm on any Cropstar instance against reports.

Talks to the instance over its HTTP API as a member of the Farm, so the same command checks
a local rehearsal and production. The reports are read locally and never sent anywhere.
For every Harvest Year with a farmdok crop production log it checks the import and compares
the log Cropstar produces with farmdok's; as an Admin, with the import's remembered answers.
For every Harvest Year with farmdok's field balance or whole-farm report it compares
Cropstar's fertiliser report with them.
"""

import getpass
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cropstar_api.eama import AreaDeclaration, EamaExportError, ProblemCode, read_export
from cropstar_api.farmdok.balance_report import BalanceReport, read_balance_report
from cropstar_api.farmdok.crop_log import CropLog, read_crop_log
from cropstar_api.farmdok.field_list import FieldList, read_field_list
from cropstar_api.farmdok.report import FarmdokError
from cropstar_api.farmdok.whole_farm_report import WholeFarmReport, read_whole_farm_report
from cropstar_api.fertiliser_reference_check import check_field_balance, check_whole_farm
from cropstar_api.reference_check import (
    Assignments,
    Finding,
    Severity,
    YearState,
    check_crop_log,
    check_crop_production_log,
    check_eama,
    check_field_list,
)

_SHAPEFILE_PARTS = {".shp", ".shx", ".dbf", ".prj", ".cpg", ".zip"}
_YEAR_IN_NAME = re.compile(r"MFA(\d{4})")
_MARKS = {Severity.OK: "✓", Severity.EXPLAINED: "≈", Severity.CHECK: "?", Severity.MISMATCH: "✗"}


@dataclass
class References:
    """The reports found in the reference folder, and notes on files that were skipped."""

    declarations: list[AreaDeclaration] = field(default_factory=list)
    field_lists: list[FieldList] = field(default_factory=list)
    logs: list[CropLog] = field(default_factory=list)
    balances: list[BalanceReport] = field(default_factory=list)
    whole_farms: list[WholeFarmReport] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


class Instance:
    """A signed-in session with a Cropstar instance."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie = ""

    def sign_in(self, email: str, password: str) -> None:
        response = self._request(
            "POST", "/api/auth/sign-in", {"email": email, "password": password}
        )
        # The session cookie is Secure; urllib's cookie jar would drop it on plain http.
        cookies = [
            header.split(";", 1)[0]
            for name, header in response.getheaders()
            if name.lower() == "set-cookie"
        ]
        self.cookie = "; ".join(cookies)

    def get(self, path: str, **query: Any) -> Any:
        suffix = f"?{urllib.parse.urlencode(query, doseq=True)}" if query else ""
        with self._request("GET", path + suffix) as response:
            return json.load(response)

    def _request(self, method: str, path: str, body: Any = None) -> Any:
        request = urllib.request.Request(
            self.base_url + path,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Cookie": self.cookie},
        )
        return urllib.request.urlopen(request, timeout=30)


def read_reports(directory: Path) -> References:
    """Every eAMA export and farmdok report at the top level of `directory`."""
    files = sorted(p for p in directory.iterdir() if p.is_file())
    found = References()
    exports: dict[str, list[Path]] = {}
    for path in files:
        if path.suffix.lower() in _SHAPEFILE_PARTS:
            year = _YEAR_IN_NAME.search(path.name)
            exports.setdefault(year.group(1) if year else "", []).append(path)
    for group in exports.values():
        try:
            found.declarations.append(read_export((p.name, p.read_bytes()) for p in group))
        except EamaExportError as error:
            codes = {p.code for p in error.problems}
            if codes != {ProblemCode.NO_FILES}:
                found.notes.append(f"eAMA-Export nicht lesbar ({', '.join(sorted(codes))})")
    for path in files:
        suffix = path.suffix.lower()
        if suffix == ".xls":
            _read_xls(path, found)
        elif suffix == ".pdf":
            try:
                found.whole_farms.append(read_whole_farm_report(path.read_bytes()))
            except FarmdokError:
                found.notes.append(
                    f"{path.name}: keine farmdok-Gesamtbetriebliche Düngerplanung, übersprungen"
                )
    return found


def _read_xls(path: Path, found: References) -> None:
    content = path.read_bytes()
    readers = (
        (read_field_list, found.field_lists),
        (read_crop_log, found.logs),
        (read_balance_report, found.balances),
    )
    for read, into in readers:
        try:
            into.append(read(content))  # type: ignore[arg-type]
            return
        except FarmdokError:
            continue
    found.notes.append(
        f"{path.name}: weder Feldstücksliste, Pflanzenbaujournal noch Schlagbilanz, übersprungen"
    )


def verify(instance: Instance, farm_id: str, references: References) -> list[Finding]:
    by_eama = {d.harvest_year: d for d in references.declarations}
    by_list = {f.harvest_year: f for f in references.field_lists}
    by_log = {log.harvest_year: log for log in references.logs}
    by_balance = {b.harvest_year: b for b in references.balances}
    by_whole_farm = {w.harvest_year: w for w in references.whole_farms}
    findings: list[Finding] = []
    assignments = Assignments({}, {}, {})
    if by_log:
        try:
            assignments = Assignments.of(
                instance.get(f"/api/farms/{farm_id}/imports/farmdok-assignments")
            )
        except urllib.error.HTTPError as error:
            findings += [
                Finding(
                    year,
                    Severity.CHECK,
                    f"Gemerkte Import-Antworten nicht lesbar (HTTP {error.code}, nur für "
                    "Admins): Kulturen, Tätigkeiten und Produkte nur nach Tabelle und Namen",
                )
                for year in sorted(by_log)
            ]
    for year in sorted({*by_eama, *by_list, *by_log}):
        state = YearState(
            plots=[
                {**f["properties"], "geometry": f["geometry"]}
                for f in instance.get(f"/api/farms/{farm_id}/plots", harvest_year=year)["features"]
            ],
            tasks=[
                t
                for t in instance.get(
                    f"/api/farms/{farm_id}/tasks", harvest_year=year, status="done"
                )
                if t["harvest_year"] == year
            ],
        )
        if year in by_eama:
            findings += check_eama(by_eama[year], state)
        elif year in by_list:
            findings += check_field_list(by_list[year], state)
        if year in by_log:
            findings += check_crop_log(by_log[year], state)
            try:
                journal = instance.get(f"/api/farms/{farm_id}/harvest-years/{year}/crop-log")
            except urllib.error.HTTPError as error:
                findings.append(
                    Finding(
                        year,
                        Severity.MISMATCH,
                        f"Cropstar-Journal nicht abrufbar (HTTP {error.code})",
                    )
                )
            else:
                findings += check_crop_production_log(by_log[year], journal, assignments)
    for year in sorted({*by_balance, *by_whole_farm}):
        findings += _check_fertiliser_report(
            instance, farm_id, year, by_balance.get(year), by_whole_farm.get(year)
        )
    return sorted(findings, key=lambda f: f.harvest_year)


def _check_fertiliser_report(
    instance: Instance,
    farm_id: str,
    year: int,
    balance: BalanceReport | None,
    whole_farm: WholeFarmReport | None,
) -> list[Finding]:
    try:
        report = instance.get(f"/api/farms/{farm_id}/harvest-years/{year}/fertiliser-report")
    except urllib.error.HTTPError as error:
        message = f"Cropstar-Düngebericht nicht abrufbar (HTTP {error.code})"
        return [Finding(year, Severity.MISMATCH, message)]
    findings = []
    if balance is not None:
        findings += check_field_balance(balance, report)
    if whole_farm is not None:
        findings += check_whole_farm(whole_farm, report)
    return findings


def run(base_url: str, email: str, farm: str, directory: Path) -> int:
    references = read_reports(directory)
    for note in references.notes:
        print(f"! {note}")
    password = os.environ.get("CROPSTAR_PASSWORD") or getpass.getpass(f"Passwort für {email}: ")
    instance = Instance(base_url)
    instance.sign_in(email, password)
    memberships = instance.get("/api/me")["memberships"]
    chosen = [m["farm"] for m in memberships if farm in (m["farm"]["id"], m["farm"]["name"])]
    if len(chosen) != 1:
        names = ", ".join(m["farm"]["name"] for m in memberships)
        print(f"Betrieb „{farm}“ nicht eindeutig gefunden. Deine Betriebe: {names}")
        return 2
    findings = verify(instance, chosen[0]["id"], references)
    year = None
    for finding in findings:
        if finding.harvest_year != year:
            year = finding.harvest_year
            print(f"\nErntejahr {year}")
        print(f"  {_MARKS[finding.severity]} {finding.message}")
    counts = {s: sum(f.severity is s for f in findings) for s in Severity}
    print(
        f"\n{counts[Severity.OK]} passt, {counts[Severity.EXPLAINED]} erklärt, "
        f"{counts[Severity.CHECK]} zu prüfen, {counts[Severity.MISMATCH]} weicht ab"
    )
    return 1 if counts[Severity.MISMATCH] else 0
