"""Install selected CDC-authored sections in the private practice manifest."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from datetime import date
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess

from artifact_lock import ArtifactBusy, hold
from console_codec import require_python_floor, use_utf8
from practice_evidence import MAX_FILE_BYTES, MAX_SOURCES
from practice_evidence_snapshot import MAX_BYTES, PRACTICE_MANIFEST_FILENAME, SnapshotEntry, _atomic_write
from repo_root import ensure_outside_checkout, output_root


CDC = "https://www.cdc.gov"
TETANUS = CDC + "/tetanus/hcp/clinical-guidance/index.html"
STREP = CDC + "/group-a-strep/hcp/clinical-guidance/strep-throat.html"
HEPB = CDC + "/hepatitis-b/hcp/vaccine-administration/index.html"
TB = CDC + "/tb-healthcare-settings/hcp/screening-testing/baseline-testing.html"
ADULT = CDC + "/vaccines/hcp/imz-schedules/adult-notes.html"
SHINGLES = CDC + "/shingles/hcp/vaccine-considerations/index.html"
HCV = CDC + "/hepatitis-c/hcp/diagnosis-testing/index.html"
STROKE = CDC + "/stroke/signs-symptoms/index.html"
LYME = CDC + "/lyme/hcp/diagnosis-testing/index.html"
COVID = CDC + "/covid/hcp/clinical-care/outpatient-treatment.html"
FLU = CDC + "/flu/hcp/antivirals/summary-clinicians.html"
REUSE = CDC + "/other/agencymaterials.html"
DECLARED_LIMITS = (
    "Only the listed CDC publisher pages and heading paths are captured.",
    "The installer verifies heading, edition, and content digest and does not grade clinical decisions.",
    "The approved passages stay in the private manifest with CDC attribution; the command takes no question text.",
)
VACCINATION = "Tetanus vaccination status evaluation"
INDICATIONS = ("TIG assessment", "TIG prophylaxis indications")
TESTING = ("Diagnosis", "Testing and diagnosis")
DIFFERENTIAL = ("Diagnosis", "Differential diagnosis")
TDAP_HEADING = "Tetanus, diphtheria, and pertussis (Tdap) vaccination"
SHINGLES_ROUTINE = "Routine recommendations"
HCV_TESTS = "Recommended tests"
HCV_ANTIBODY = (HCV_TESTS, "HCV antibody tests")
HCV_RNA = (HCV_TESTS, "NAT testing for HCV RNA detection")
DOCUMENTS = {
    TETANUS: ("Clinical Guidance for Wound Management to Prevent Tetanus", "tetanus wound booster TIG", (
        ("Wound assessment and care", "Assessment"),
        (VACCINATION, "Vaccination not recommended"),
        *((VACCINATION, "Vaccination recommended", group) for group in (
            "For all wounds", "For clean and minor wounds", "For dirty or major wounds")),
        (*INDICATIONS, "For clean and minor wounds"),
        (*INDICATIONS, "For dirty or major wounds"),
        ("TIG assessment", "Care"),
    )),
    STREP: ("Clinical Guidance for Group A Streptococcal Pharyngitis", "group A strep pharyngitis RADT", (
        (*DIFFERENTIAL, "Clinical examination only with viral symptoms"),
        (*DIFFERENTIAL, "No viral symptoms? Tests are needed"),
        (*TESTING, "Positive RADT or culture"),
        (*TESTING, "Negative RADT"),
        ("Treatment",),
    )),
    HEPB: ("Hepatitis B Vaccine Administration", "ACIP hepatitis B HepB vaccine eligibility", (
        ("Who should be vaccinated",),
    )),
    TB: ("Baseline Tuberculosis Screening and Testing for Health Care Personnel",
         "occupational TB tuberculosis healthcare personnel baseline screening BCG IGRA", (
             ("TB Screening and Testing for Health Care Personnel",),
             ("Health Care Personnel Baseline Individual TB Risk Assessment",),
             ("Baseline TB Blood Test for Health Care Personnel",),
             ("Screening Health Care Personnel with a Prior Positive TB Test Result",),
         )),
    ADULT: ("Adult Immunization Schedule Notes", "adult immunization Tdap tetanus booster pertussis varicella pregnancy", (
        ("Notes", TDAP_HEADING, "Routine vaccination"),
        ("Notes", TDAP_HEADING, "Special situations"),
        ("Notes", "Varicella vaccination", "Special situations"),
    )),
    SHINGLES: ("Shingles Vaccine Recommendations", "shingles herpes zoster Shingrix recombinant zoster vaccine RZV", (
        (SHINGLES_ROUTINE, "People 50 years old and older"),
        (SHINGLES_ROUTINE, "If more than 6 months elapsed since first dose"),
        (SHINGLES_ROUTINE, "Immunocompromised adults 19 years and older"),
    )),
    HCV: ("Clinical Screening and Diagnosis for Hepatitis C", "hepatitis C HCV screening antibody RNA diagnosis NAT", (
        ("Who to test and screen", "Universal screening"),
        ("Who to test and screen", "Routine periodic testing"),
        (HCV_TESTS,),
        (*HCV_ANTIBODY, "Nonreactive/negative HCV antibody results"),
        (*HCV_ANTIBODY, "Reactive/positive HCV antibody results"),
        (*HCV_RNA, "Negative HCV RNA results"),
        (*HCV_RNA, "Positive HCV RNA results"),
    )),
    STROKE: ("Signs and Symptoms of Stroke", "stroke symptoms TIA transient ischemic attack emergency recognition", (
        ("Signs and symptoms", "What are the signs of stroke in men and women?"),
        ("When to seek emergency help", "B.E. F.A.S.T to identify stroke"),
        ("When to seek emergency help", 'What should I do to treat a transient ischemic attack ("mini-stroke")?'),
    )),
    LYME: ("Clinical Testing and Diagnosis for Lyme Disease", "Lyme disease antibody diagnosis two-step serology", (
        ("Considerations",),
        ("Recommended tests",),
    )),
    COVID: ("COVID-19 Treatment Clinical Care for Outpatients", "COVID-19 outpatient antiviral treatment timing", (
        ("Who qualifies for treatment",),
        ("Who qualifies for treatment", "Risk Factor"),
        ("Treatment options for COVID-19", "Oral ritonavir-boosted nirmatrelvir (Paxlovid)"),
        ("Treatment options for COVID-19", "Intravenous remdesivir (Veklury)"),
    )),
    FLU: ("Influenza Antiviral Medications: Summary for Clinicians", "influenza antiviral influenza oseltamivir treatment", (
        ("Priority Groups for Antiviral Treatment of Influenza",),
        ("Priority Groups for Antiviral Treatment of Influenza", "Antiviral Drug Options"),
        ("Treatment Considerations for Patients Hospitalized with Suspected or Confirmed Influenza",),
    )),
}


class PublisherSections(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.version = ""
        self.in_main = False
        self.content_depth = 0
        self.headings: dict[int, str] = {}
        self.parts: dict[tuple[str, ...], list[list[str]]] = {}
        self.blocks: list[tuple[str, list[str], int]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        fields = dict(attrs)
        if tag == "main":
            self.in_main = True
        if not self.in_main:
            return
        classes = (fields.get("class") or "").split()
        if tag == "time" and "cdc-page-title-bar__item--date" in classes:
            self.version = (fields.get("datetime") or "")[:10]
        if tag == "div" and (self.content_depth or fields.get("id") == "content"):
            self.content_depth += 1
        prose = tag in {"p", "li"} or tag == "div" and ("cdc-callout__content" in classes or "callout-desc" in classes)
        level = int(tag[1]) if tag in {"h2", "h3", "h4"} else 0
        if "cdc-callout__heading" in classes or tag == "h2" and "accordion-header" in classes:
            level = 4
        if tag == "h1" or self.content_depth and (level or prose):
            text: list[str] = []
            self.blocks.append((tag, text, level))
            if prose:
                self.parts.setdefault(tuple(self.headings.values()), []).append(text)

    def handle_data(self, data: str) -> None:
        if self.blocks:
            self.blocks[-1][1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "main":
            self.in_main = False
        if tag == "div" and self.content_depth:
            self.content_depth -= 1
        if not self.blocks or self.blocks[-1][0] != tag:
            return
        _, fragments, level = self.blocks.pop()
        heading = " ".join("".join(fragments).replace("\u200e", "").split())
        if tag == "h1":
            self.title = heading
        elif level:
            self.headings = {n: value for n, value in self.headings.items() if n < level}
            self.headings[level] = heading


def _download(url: str) -> str:
    completed = subprocess.run(
        ["curl", "--disable", "--proto", "=https", "--max-redirs", "0", "--fail", "--silent", "--show-error",
         "--max-time", "12", "--max-filesize", str(MAX_BYTES), url],
        capture_output=True, check=True, timeout=15,
    )
    if len(completed.stdout) > MAX_BYTES:
        raise ValueError(f"CDC response exceeded the permitted size: {url}")
    return completed.stdout.decode("utf-8")


def _retain_unrelated(manifest: Path, replacements: set[tuple[str, str]]) -> list[dict]:
    if manifest.is_symlink() or manifest.exists() and not manifest.is_file():
        raise ValueError("The local practice manifest must be a regular file.")
    if not manifest.exists():
        return []
    with manifest.open("rb") as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    records = json.loads(raw) if len(raw) <= MAX_FILE_BYTES else None
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError("The existing practice manifest is not a bounded list of entries.")
    return [row for row in records if (str(row.get("url")), str(row.get("section"))) not in replacements]


def materialize(root: Path, download: Callable[[str], str] = _download) -> list[SnapshotEntry]:
    """Read every approved section before replacing its local manifest entry."""
    if root.is_symlink():
        raise ValueError("The practice evidence directory must not be a symbolic link.")
    observed = date.today()
    captures: list[tuple[SnapshotEntry, bytes]] = []
    for url, (title, topic, sections) in DOCUMENTS.items():
        parser = PublisherSections()
        parser.feed(download(url))
        parser.close()
        if parser.title != title or not parser.version or date.fromisoformat(parser.version) > observed:
            raise ValueError(f"CDC title or edition could not be verified: {url}")
        for headings in sections:
            section = " — ".join(headings)
            lines = [" ".join("".join(block).split()) for block in parser.parts.get(headings, [])]
            prose = "\n".join(line for line in lines if line)
            if not prose:
                raise ValueError(f"CDC section unavailable: {section} ({url})")
            content = f"{section}\n{prose}\n".encode("utf-8")
            if len(content) > MAX_FILE_BYTES or b"\0" in content:
                raise ValueError(f"CDC section exceeds the permitted evidence bounds: {section}")
            digest = hashlib.sha256(content).hexdigest()
            entry: SnapshotEntry = {"path": f"cdc-{digest}.txt", "title": f"CDC {title}", "section": section,
                                    "url": url, "primary": True, "topic": topic, "version": parser.version,
                                    "active": True, "observed": observed.isoformat(), "sha256": digest}
            captures.append((entry, content))

    destination = root.resolve()
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    manifest = destination / PRACTICE_MANIFEST_FILENAME
    entries = [entry for entry, _ in captures]
    with hold(manifest, "refresh approved CDC practice references"):
        if root.is_symlink() or root.resolve() != destination:
            raise ValueError("The practice evidence directory changed to a symbolic link.")
        retained = _retain_unrelated(manifest, {(entry["url"], entry["section"]) for entry in entries})
        rows = [*retained, *entries]
        encoded_manifest = (json.dumps(rows, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if len(rows) > MAX_SOURCES or len(encoded_manifest) > MAX_FILE_BYTES:
            raise ValueError("The updated practice manifest would exceed its permitted capacity.")
        for entry, content in captures:
            _atomic_write(destination / entry["path"], content)
        notice = ("Source: CDC. Use of these materials does not imply endorsement by CDC, ATSDR, HHS, "
                  f"or the United States Government. Reuse notice: {REUSE}\n"
                  + "\n".join(DOCUMENTS) + "\n")
        _atomic_write(destination / "CDC-ATTRIBUTION.txt", notice.encode("utf-8"))
        _atomic_write(manifest, encoded_manifest)
    return entries


def main() -> int:
    default = output_root() / "practice-sources"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=default,
                        help="private directory for approved practice evidence")
    args = parser.parse_args()
    try:
        root = args.root.absolute()
        if root == default.absolute():
            if root.parent.is_symlink():
                raise ValueError("The default output directory must not be a symbolic link.")
        else:
            ensure_outside_checkout(root.resolve(), detail="Alternate CDC evidence directories stay outside worktrees.")
        entries = materialize(root)
    except (ArtifactBusy, OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"CDC practice references unavailable: {error}\n")
    print(json.dumps({"manifest": str(root / PRACTICE_MANIFEST_FILENAME), "sections": len(entries), "sources": list(DOCUMENTS),
                      "observed": entries[0]["observed"], "reuse_notice": REUSE}, indent=2))
    return 0


if __name__ == "__main__":
    use_utf8()
    require_python_floor()
    raise SystemExit(main())
