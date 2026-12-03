"""Retrieve bounded source excerpts and citation locators for a practice question."""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import os
import re
import sqlite3
import stat
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack, closing
from dataclasses import dataclass, replace
from datetime import date
from itertools import pairwise
from pathlib import Path, PurePosixPath, PureWindowsPath
from subprocess import SubprocessError
from typing import TYPE_CHECKING, Literal, TypedDict
from urllib.parse import urlsplit

import artifact_provenance
import coverage_registry
import guidelines_catalog
import guidelines_currency
import guidelines_search
from practice_age_rows import GRADE_HEADER, select_age_row
import practice_evidence_snapshot
from practice_scope import CLEARANCE_CHECK, absent_context, contradicts_context
from repo_root import output_root

if TYPE_CHECKING:
    from practice_publisher_lookup import PublisherLookup

MAX_PASSAGES = 4
MAX_PASSAGE_CHARS = 700
MAX_QUESTION_CHARS = 8_000
MAX_FILE_BYTES = 1_000_000
MAX_SOURCES = 128
MAX_LOCATORS = 3
MAX_LOOKUP_FILES = 12
MAX_LOOKUP_PASSAGES = 2
DECLARED_LIMITS = (
    "Retrieval ranks bounded available passages; a missing passage is not a clinical evidence verdict.",
    "Publisher metadata and threshold locators do not establish primary support.",
    "Follow-up reads one unchanged manifest document and edition within the original source set.",
    "Live acquisition sends only fixed approved document URLs and makes up to three requests per batch.",
)
LOCATOR_REGISTRY = "reference/blind-practice-locators.json"
REPO_ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z\d]+")
ISSUER_ORIGINS = {
    "cdc": {"cdc.gov"},
    "centers for disease control and prevention": {"cdc.gov"},
    "nice": {"nice.org.uk"},
    "national institute for health and care excellence": {"nice.org.uk"},
    "uspstf": {"uspreventiveservicestaskforce.org"},
    "us preventive services task force": {"uspreventiveservicestaskforce.org"},
    "u s preventive services task force": {"uspreventiveservicestaskforce.org"},
    "united states preventive services task force": {"uspreventiveservicestaskforce.org"},
    "fda": {"fda.gov", "accessdata.fda.gov"},
    "food and drug administration": {"fda.gov", "accessdata.fda.gov"},
    "acc": {"acc.org", "jacc.org"},
    "american college of cardiology": {"acc.org", "jacc.org"},
    "aha": {"heart.org", "ahajournals.org"},
    "american heart association": {"heart.org", "ahajournals.org"},
    "acc aha": {"acc.org", "jacc.org", "heart.org", "ahajournals.org"},
    "aha acc": {"acc.org", "jacc.org", "heart.org", "ahajournals.org"},
}
ISSUER_QUESTION_MODIFIERS = (
    "applicable|appropriate|current|definite|definitive|exact|explicit|initial|latest|"
    "official|preferred|relevant|routine|specific|unconditional|usual"
)
STOP_WORDS = frozenset("""
    about after again also and are been before being but can could does during each
    first following from had has have her here him his how into its may most next
    now one only ought out patient per she should shows some than that the their
    them then there these they this those through too use very was were what when
    where which who whom will with would year years yes you your
""".split())

Status = Literal["primary_evidence", "locator_only", "access_failure", "no_match"]


class PassageTableContext(TypedDict, total=False):
    table_header: str
    lookup_origin: str
    document_digest: str


class Passage(PassageTableContext):
    id: str
    text: str
    title: str
    section: str
    url: str
    primary: bool
    topic: str
    version: str
    source_path: str
    freshness: str
    edition_observed: str


class OfficialLocator(TypedDict):
    id: str
    title: str
    section: str
    url: str
    access: str


class RetrievalLocators(TypedDict, total=False):
    locators: list[OfficialLocator]


class Retrieval(RetrievalLocators):
    status: Status
    passages: list[Passage]
    issues: list[str]


@dataclass(frozen=True)
class LocatorRule:
    locator: OfficialLocator
    topic_phrases: tuple[str, ...]
    authorities: tuple[str, ...]
    decisions: tuple[str, ...]
    fallback: tuple[str, ...]
    populations: tuple[str, ...]
    excluded_populations: tuple[str, ...]
    index_document: str = ""
    index_terms: tuple[str, ...] = ()


@dataclass(frozen=True)
class LocatorScope:
    matches: tuple[LocatorRule, ...] = ()
    routed_urls: frozenset[tuple[str, str]] = frozenset()
    named: bool = False
    issuer_hosts: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Source:
    path: str
    title: str
    section: str
    url: str
    primary: bool
    topic: str
    version: str
    freshness: str
    edition_observed: str = ""

    def passage(self, text: str, table_header: str | None = None) -> Passage:
        identity = "\0".join((self.path, self.version, self.section, self.url, text))
        result: Passage = {
            "id": hashlib.sha256(identity.encode()).hexdigest()[:24],
            "text": text,
            "title": self.title,
            "section": self.section,
            "url": self.url,
            "primary": self.primary,
            "topic": self.topic,
            "version": self.version,
            "source_path": self.path,
            "freshness": self.freshness,
            "edition_observed": self.edition_observed,
        }
        if table_header is not None:
            result["table_header"] = table_header
        return result


@dataclass(frozen=True)
class DocumentMatch:
    source: Source
    length: int
    terms: dict[str, int]
    excerpt: str
    excerpt_matches: int
    digest: str
    table_header: str | None = None


def _words(text: str) -> list[str]:
    return [word for word in guidelines_search.tokens(text) if len(word) >= 3 and word not in STOP_WORDS]


def _source_url(value: str) -> str:
    if any(character.isspace() or ord(character) < 32 for character in value):
        return ""
    try:
        parsed = urlsplit(value)
        if parsed.scheme in {"https", "http"} and parsed.hostname and not (parsed.username or parsed.password):
            return value
    except ValueError:
        pass
    return ""


def _phrase_text(text: str) -> str:
    return " " + " ".join(WORD.findall(text.casefold())) + " "


def _phrases(values: object) -> tuple[str, ...]:
    if not isinstance(values, list) or len(values) > 24:
        return ()
    phrases = (_phrase_text(value) for value in values if isinstance(value, str) and len(value) <= 100)
    return tuple(phrase for phrase in phrases if phrase.strip())


def _contains(phrases: tuple[str, ...], text: str) -> bool:
    return any(phrase in text for phrase in phrases)


def _locator_url(value: str) -> tuple[str, str]:
    parsed = urlsplit(value)
    return (parsed.hostname or "").removeprefix("www."), parsed.path.rstrip("/")


def _locator_group(rule: LocatorRule) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    return _locator_url(rule.locator["url"])[0], rule.topic_phrases, rule.decisions


def _requested_issuers(question: str, rules: list[LocatorRule]) -> tuple[frozenset[str], bool]:
    clauses = re.split(r"(?<!\b[a-z]\.)(?<=[.!?])\s+|[;,\n]+|\b(?:but|yet)\b", question.strip(), flags=re.IGNORECASE)
    available = {alias: set(hosts) for alias, hosts in ISSUER_ORIGINS.items()}
    for rule in rules:
        host = _locator_url(rule.locator["url"])[0]
        for alias in rule.authorities:
            available.setdefault(alias.strip(), set()).add(host)
    text = _phrase_text(question)
    mentioned = [hosts for alias, hosts in available.items() if f" {alias} " in text]
    joint = re.search(r"\bboth\s+(?:published\s+)?(?:schedules|sources|issuers|authorities|guidelines)\b", question, re.I)
    comparison = any(
        re.search(r"\b(?:compare|contrast|versus|respectively)\b", clause, re.IGNORECASE)
        for clause in clauses
    )
    if joint or comparison:
        distinct = any(left.isdisjoint(right) for i, left in enumerate(mentioned) for right in mentioned[i + 1:])
        return (frozenset().union(*mentioned) if distinct else frozenset()), True
    for clause in reversed(clauses):
        text = _phrase_text(clause)
        selected = set()
        for alias, hosts in available.items():
            qualified = re.search(
                rf"\b(?:(?:according to|under|per|specifically by|recommended by|supported by|based on|"
                rf"does|do|would) |(?:which|what) (?:(?:{ISSUER_QUESTION_MODIFIERS}) ){{0,3}})"
                rf"(?:the )?{re.escape(alias)}\b",
                text,
            )
            if qualified and not re.search(
                r"\b(?:previously|previous|historically|formerly|used to|last year)\b|\b(?:not|rather than)\s*$",
                text[:qualified.start()],
            ):
                selected.update(hosts)
        if selected:
            return frozenset(selected), False
    final = _phrase_text(clauses[-1])
    selected = {host for alias, hosts in available.items() if final.startswith(f" {alias} ") for host in hosts}
    if clauses[-1].endswith("?") and not re.search(r"\b(?:previously|historically|formerly|used to|last year)\b", final):
        return frozenset(selected), False
    return frozenset(), False


def _locator_rules() -> list[LocatorRule]:
    try:
        rows = json.loads(_read(REPO_ROOT, LOCATOR_REGISTRY))
    except (OSError, RuntimeError, ValueError):
        rows = []
    if not isinstance(rows, list) or len(rows) > MAX_SOURCES:
        rows = []
    rules: list[LocatorRule] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        fields = {}
        for key in ("id", "title", "section", "url", "access"):
            value = row.get(key)
            if isinstance(value, str) and value.strip() and len(value) <= 400 and value.isprintable():
                fields[key] = value.strip()
        if len(fields) != 5 or fields["id"] in seen or not _source_url(fields["url"]).startswith("https://"):
            continue
        seen.add(fields["id"])
        locator: OfficialLocator = {
            "id": fields["id"], "title": fields["title"], "section": fields["section"],
            "url": fields["url"], "access": fields["access"],
        }
        rules.append(LocatorRule(locator, _phrases(row.get("terms")), _phrases(row.get("authorities")),
                                 _phrases(row.get("decision_terms")), _phrases(row.get("fallback_terms")),
                                 _phrases(row.get("population_terms")), _phrases(row.get("excluded_population_terms")),
                                 str(row.get("index_document", "")), _phrases(row.get("index_terms"))))
    return rules


def _official_locators(question: str, *, use_topics: bool = True) -> LocatorScope:
    rules = _locator_rules()
    text = _phrase_text(question)
    request = _phrase_text(re.split(r"(?<=[.!?])\s+|\n+", question.strip())[-1])
    hosts, comparison = _requested_issuers(question, rules)
    if comparison:
        return LocatorScope(issuer_hosts=hosts)
    absences = absent_context(question)
    topical = [rule for rule in rules if use_topics and _contains(rule.topic_phrases, text)
               and not contradicts_context(absences, rule.locator["title"], rule.locator["section"])]
    if not topical:
        return LocatorScope(issuer_hosts=hosts)
    decision_text = request if any(_contains(rule.decisions, request) for rule in topical) else text
    has_decision = any(_contains(rule.decisions, decision_text) for rule in topical)
    routed = frozenset(_locator_url(rule.locator["url"]) for rule in topical if rule.decisions)
    named = len(hosts) == 1 and any(_locator_url(rule.locator["url"])[0] in hosts for rule in topical)
    eligible = [rule for rule in topical if (
        not rule.decisions or _contains(rule.decisions, decision_text)
        or (not has_decision and _contains(rule.fallback, text))
    ) and (not rule.populations or _contains(rule.populations, text))
        and not _contains(rule.excluded_populations, text)
        and (not hosts or _locator_url(rule.locator["url"])[0] in hosts)]
    specific = {_locator_group(rule) for rule in eligible if rule.populations}
    matches = (rule for rule in eligible if rule.populations or _locator_group(rule) not in specific)
    ranked = heapq.nlargest(MAX_LOCATORS, matches, key=lambda rule: max(
        len(phrase.split()) for phrase in rule.topic_phrases if phrase in text
    ))
    return LocatorScope(tuple(ranked), routed, named, hosts)


def _document_url(value: str) -> str:
    return value.partition("#")[0]


def _in_locator_scope(passage: Passage, scope: LocatorScope) -> bool:
    if not passage["primary"]:
        return True
    url = _locator_url(passage["url"])
    if scope.issuer_hosts:
        parsed = urlsplit(passage["url"])
        try:
            if parsed.scheme != "https" or parsed.port not in {None, 443} or url[0] not in scope.issuer_hosts or not passage["version"]:
                return False
        except ValueError:
            return False
    matched_urls = {_locator_url(rule.locator["url"]) for rule in scope.matches}
    if scope.named or url in scope.routed_urls or any(rule.populations for rule in scope.matches):
        return url in matched_urls
    if not scope.matches or url in matched_urls:
        return True
    metadata = _phrase_text(f"{passage['title']} {passage['topic']} {passage['section']}")
    text = _phrase_text(f"{passage['title']} {passage['topic']} {passage['section']} {passage['text']}")
    return any(_contains(rule.topic_phrases, metadata) and _contains(rule.decisions, metadata)
               if rule.decisions else _contains(rule.topic_phrases, text) for rule in scope.matches)


def _read(root: Path, relative: str) -> str:
    location = PurePosixPath(relative)
    if not location.parts or location.is_absolute() or ".." in location.parts or (
        "\\" in relative or ":" in relative or PureWindowsPath(relative).drive
    ):
        raise ValueError("source path is outside the corpus")
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        with ExitStack() as cleanup:
            directory = os.open(root, directory_flags)
            cleanup.callback(os.close, directory)
            for part in location.parts[:-1]:
                directory = os.open(part, directory_flags, dir_fd=directory)
                cleanup.callback(os.close, directory)
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            descriptor = os.open(location.parts[-1], flags, dir_fd=directory)
            with os.fdopen(descriptor, "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError("source must be a regular text file")
                data = stream.read(MAX_FILE_BYTES + 1)
    else:
        path = (root / location).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError("source path is unavailable or outside the corpus")
        with path.open("rb") as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES or b"\0" in data or not data.strip():
        raise ValueError("source is not a bounded text file")
    return data.decode("utf-8")


def _manifest_source(entry: object) -> Source | None:
    if not isinstance(entry, dict) or type(entry.get("active")) is not bool or type(entry.get("primary")) is not bool:
        raise ValueError("source flags must be boolean")
    if not entry["active"]:
        return None
    fields: dict[str, str] = {}
    for key in ("path", "title", "section", "url", "topic", "version"):
        value = entry.get(key)
        if key == "version" and type(value) is int:
            value = str(value)
        if not isinstance(value, str) or not value.strip() or len(value) > 400 or not value.isprintable():
            raise ValueError("source metadata is incomplete")
        fields[key] = value.strip()
    if not _source_url(fields["url"]):
        raise ValueError("source URL is invalid")
    return Source(
        fields["path"], fields["title"], fields["section"], fields["url"], entry["primary"],
        fields["topic"], fields["version"], "manifest_active",
    )


def _chunks(text: str, *, preserve_sentences: bool = False) -> Iterator[str]:
    text = re.sub(r"(?m)^ {0,3}#{1,6}[ \t]+.*$", "", text)
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        while len(paragraph) > MAX_PASSAGE_CHARS:
            end = paragraph.rfind(" ", 0, MAX_PASSAGE_CHARS + 1)
            if preserve_sentences:
                boundaries = list(re.finditer(r"[.!?](?=\s+[A-Z0-9])", paragraph[:MAX_PASSAGE_CHARS + 1]))
                if boundaries and boundaries[-1].end() >= MAX_PASSAGE_CHARS // 2:
                    end = boundaries[-1].end()
            end = end if end >= MAX_PASSAGE_CHARS // 2 else MAX_PASSAGE_CHARS
            yield paragraph[:end]
            paragraph = paragraph[end:].lstrip()
        if paragraph:
            yield paragraph


def _score(passage: str, query: set[str], metadata: str = "") -> tuple[int, int]:
    content = set(_words(passage)) & query
    context = set(_words(metadata)) & query
    if not content or len(content | context) < min(2, len(query)):
        return (0, 0)
    return (2 * len(content) + len(context), len(content))


def _excerpt_score(text: str, query: set[str]) -> tuple[int, int]:
    overlap = set(WORD.findall(text.casefold())) & query
    meaningful = {term for term in overlap if term not in STOP_WORDS and (len(term) >= 3 or term.isdecimal())}
    return len(meaningful), len(overlap)


def _requested_pairs(text: str) -> set[tuple[str, str]]:
    words = WORD.findall(text.casefold())
    return {(left, right) for left, right in pairwise(words)
            if len(left) >= 4 and len(right) >= 4 and left not in STOP_WORDS and right not in STOP_WORDS}


def _decision_excerpt_score(text: str, query: set[str], requested: set[tuple[str, str]]) -> tuple[int, int, int]:
    meaningful, overlap = _excerpt_score(text, query)
    return meaningful, len(_requested_pairs(text) & requested) if requested else 0, overlap


def _manifest_candidates(
    root: Path, question: str, issues: set[str], *, public_snapshot: bool = False, verified_local: bool = False,
    within: tuple[str, str] | None = None, exclude: frozenset[str] = frozenset(), publisher_url: str | None = None,
) -> Iterator[tuple[tuple[float, int], Passage]]:
    try:
        root = root.resolve()
        entries = json.loads(_read(root, practice_evidence_snapshot.PRACTICE_MANIFEST_FILENAME))
        if not isinstance(entries, list) or len(entries) > MAX_SOURCES:
            raise ValueError("manifest must be a bounded array")
    except (OSError, RuntimeError, ValueError):
        issues.add("local_manifest_unavailable" if verified_local else
                   "snapshot_unavailable" if public_snapshot else "manifest_unavailable")
        return

    query = set(WORD.findall(question.casefold()))
    preserve_sentences = CLEARANCE_CHECK.search(question) is not None
    requested = _requested_pairs(re.split(r"(?<=[.!?])\s+|\n+", question.strip())[-1]) if within else set()
    publisher_sections: frozenset[str] = frozenset()
    publisher_title = None
    if publisher_url is not None:
        from practice_publisher_lookup import approved_sections, approved_title

        publisher_sections = approved_sections(publisher_url)
        publisher_title = approved_title(publisher_url)
    documents: list[DocumentMatch] = []
    blocked_topic_matches = 0
    matched_files = 0
    document_frequency: Counter[str] = Counter()
    for entry in entries:
        try:
            source = _manifest_source(entry)
        except ValueError:
            issues.add("manifest_entry_invalid")
            continue
        if source is None or (within is not None and (not source.primary or (_document_url(source.url), source.version) != within)):
            continue
        if publisher_url is not None and (not source.primary or source.url != publisher_url
                                          or source.title != publisher_title or source.section not in publisher_sections):
            continue
        matched_files += 1
        if within is not None and matched_files > MAX_LOOKUP_FILES:
            issues.add("document_lookup_bound_exceeded")
            return
        try:
            text = _read(root, source.path)
        except (OSError, RuntimeError, ValueError):
            issues.add("source_unavailable")
            if source.primary:
                blocked_topic_matches = max(blocked_topic_matches, len(set(_words(source.topic)) & query))
            continue
        digest = hashlib.sha256(text.encode()).hexdigest()
        if public_snapshot or (verified_local and source.primary) or "observed" in entry or "sha256" in entry:
            try:
                observed = date.fromisoformat(entry["observed"])
                if not 0 <= (date.today() - observed).days <= practice_evidence_snapshot.REFRESH_AFTER_DAYS:
                    raise ValueError("publisher snapshot is outside its refresh interval")
                if digest != entry["sha256"]:
                    raise ValueError("publisher snapshot changed after capture")
            except (KeyError, TypeError, ValueError):
                issues.add("local_source_unverified" if verified_local else "snapshot_unverified")
                continue
            source = Source(
                source.path, source.title, source.section, source.url, source.primary, source.topic,
                source.version, "authorized_local_observed" if verified_local else "publisher_observed", observed.isoformat(),
            )
        tokens = WORD.findall(f"{source.title} {source.topic} {text}".casefold())
        matching = Counter(word for word in tokens if word in query)
        document_frequency.update(matching.keys())
        excerpt = max((chunk for chunk in _chunks(text, preserve_sentences=preserve_sentences) if chunk not in exclude),
                      key=lambda chunk: _decision_excerpt_score(chunk, query, requested), default="")
        table_header = None
        if public_snapshot and source.section == "Recommendation Summary":
            age_row = select_age_row(question, text)
            if age_row and age_row not in exclude and len(age_row) + 1 + len(GRADE_HEADER) <= MAX_PASSAGE_CHARS:
                excerpt = age_row
                table_header = GRADE_HEADER
        excerpt_matches = _excerpt_score(excerpt, query)[0]
        documents.append(DocumentMatch(source, len(tokens), dict(matching), excerpt, excerpt_matches, digest, table_header))

    if not documents:
        return
    available_topic_matches = max(
        (len(set(_words(doc.source.topic)) & query) for doc in documents if doc.source.primary), default=0
    )
    if blocked_topic_matches >= 2 and blocked_topic_matches > available_topic_matches:
        issues.add("governing_source_unavailable")
        return
    average_length = sum(document.length for document in documents) / len(documents) or 1
    weights = {
        word: math.log1p((len(documents) - count + 0.5) / (count + 0.5))
        for word, count in document_frequency.items()
    }
    origin = ("approved_publisher_lookup" if publisher_url else "publisher_snapshot" if public_snapshot
              else "approved_local" if verified_local else "explicit_manifest")
    grouped: dict[tuple[str, str], list[tuple[str, ...]]] = {}
    for row in documents:
        source = row.source
        if source.primary:
            key = (_document_url(source.url), source.version)
            grouped.setdefault(key, []).append((source.path, source.section, source.title, source.edition_observed, row.digest))
    fingerprints = {key: hashlib.sha256(json.dumps(sorted(values), ensure_ascii=False).encode()).hexdigest()
                    for key, values in grouped.items()}
    for document in sorted(documents, key=lambda item: item.source.path):
        if not document.excerpt_matches:
            continue
        normalization = 1.2 * (0.25 + 0.75 * document.length / average_length)
        score = math.fsum(
            weights[word] * frequency * 2.2 / (frequency + normalization)
            for word, frequency in document.terms.items()
        )
        if public_snapshot:
            topic_words = set(_words(document.source.topic)) & query
            if not topic_words and document.excerpt_matches < 2:
                continue
            score += math.fsum(weights[word] for word in topic_words if word in weights)
        if score:
            source = document.source
            passage = source.passage(document.excerpt, document.table_header)
            if source.primary:
                passage["lookup_origin"] = origin
                passage["document_digest"] = fingerprints[(_document_url(source.url), source.version)]
            yield (score, document.excerpt_matches), passage


def lookup_again(question: str, packet: Retrieval, source_root: Path | None, source_id: str) -> list[Passage]:
    """Return new bounded excerpts from the same unchanged authorized document and edition."""
    anchor = next((p for p in packet["passages"] if p["primary"] and p["id"] == source_id), None)
    if anchor is None or not anchor.get("document_digest") or not anchor["version"]:
        return []
    origin = anchor.get("lookup_origin")
    public_snapshot = origin == "publisher_snapshot"
    verified_local = origin == "approved_local"
    publisher_url = None
    if source_root is not None:
        if origin != "explicit_manifest":
            return []
        root = source_root
    elif origin == "publisher_snapshot":
        root = practice_evidence_snapshot.snapshot_root()
    elif origin == "approved_local":
        root = output_root() / "practice-sources"
        if root.is_symlink():
            return []
    elif origin == "approved_publisher_lookup":
        from practice_publisher_lookup import APPROVED_URLS, CACHE_NAME, USPSTF_STATEMENTS, document_path

        publisher_url = anchor["url"]
        if publisher_url not in APPROVED_URLS:
            return []
        cache = output_root() / CACHE_NAME
        root = document_path(cache, publisher_url)
        if cache.parent.is_symlink() or cache.is_symlink() or root.is_symlink():
            return []
        public_snapshot = publisher_url in USPSTF_STATEMENTS
        verified_local = not public_snapshot
    else:
        return []
    within = (_document_url(anchor["url"]), anchor["version"])
    exclude = frozenset(p["text"] for p in packet["passages"] if (_document_url(p["url"]), p["version"]) == within)
    issues: set[str] = set()
    candidates = _manifest_candidates(root, question[:MAX_QUESTION_CHARS], issues, public_snapshot=public_snapshot,
                                      verified_local=verified_local, within=within, exclude=exclude, publisher_url=publisher_url)
    ranked = heapq.nlargest(MAX_LOOKUP_PASSAGES, candidates, key=lambda candidate: candidate[0])
    return [passage for _, passage in ranked if passage.get("document_digest") == anchor["document_digest"]]


def _catalog_url(citation: str) -> str:
    doi = re.fullmatch(r"10\.\d{4,9}/\S+", citation)
    return f"https://doi.org/{doi[0]}" if doi else _source_url(citation)


def _edition_passages(
    index: sqlite3.Connection, doc_id: str, fts_query: str, query: set[str], question: str, source: Source,
) -> Iterator[tuple[tuple[float, int], Passage]]:
    rows = index.execute(
        "SELECT p.number, p.text FROM page_fts JOIN page p ON p.page_id = page_fts.rowid "
        "JOIN document d ON d.doc_pk = p.doc_pk WHERE page_fts MATCH ? AND d.doc_id = ? "
        "ORDER BY bm25(page_fts) LIMIT 24", (fts_query, doc_id),
    )
    pairs = _requested_pairs(question)
    candidates = []
    frequencies: Counter[str] = Counter()
    for page, text in rows:
        # Extract neighboring PDF lines together so headings and wrapped rules keep their scope.
        lines = text.splitlines()
        for start in range(0, len(lines), 2):
            excerpt = ""
            for line in lines[start:start + 6]:
                if len(excerpt) + len(line) + 1 > MAX_PASSAGE_CHARS:
                    break
                excerpt = (excerpt + "\n" + line).strip()
            if not excerpt:
                continue
            terms = set(_words(excerpt)) & query
            if terms:
                frequencies.update(terms)
                candidates.append((page, start, excerpt, terms))
    weights = {term: math.log1p(len(candidates) / count) for term, count in frequencies.items()}
    ranked = []
    for page, start, excerpt, terms in candidates:
        if len(terms) < min(2, len(query)):
            continue
        paired = _requested_pairs(excerpt) & pairs
        score = (math.fsum(weights[t] for t in sorted(terms))
                 + math.fsum(weights.get(a, 0) + weights.get(b, 0) for a, b in sorted(paired)))
        rank = (score, len(terms))
        ranked.append((rank, page, start, excerpt))
    selected: list[tuple[int, int]] = []
    for rank, page, start, excerpt in sorted(ranked, reverse=True):
        if any(p == page and abs(line - start) < 6 for p, line in selected):
            continue
        selected.append((page, start))
        yield rank, replace(source, section=f"Page {page}").passage(excerpt)
        if len(selected) == MAX_PASSAGES:
            break


def _index_passages(
    question: str, words: list[str], catalog: list[guidelines_catalog.Row], registry: guidelines_currency.Registry,
    issues: set[str],
) -> Iterator[tuple[tuple[float, int], Passage]]:
    editions = {(entry.society, entry.filename): entry for entry in registry.documents}
    normalized = _phrase_text(question)
    matched = {rule.index_document: rule.locator["url"] for rule in _locator_rules()
               if rule.index_document and _contains(rule.index_terms, normalized)}
    sources = {}
    for row in catalog:
        edition = editions.get((row.society, row.filename))
        if edition is None or edition.verdict != "current" or edition.superseded_by:
            continue
        path = f"{row.society}/{row.filename}"
        doc_id = path.removesuffix(".pdf")
        url = _catalog_url(row.citation) or _catalog_url(edition.join_value) or matched.get(doc_id)
        if url and row.cls in {"guideline", "recommendation-statement"}:
            sources[doc_id] = Source(path, row.title, "", url, True, row.topic, row.year,
                                     "registry_current", edition.observed)
    query = set(words)
    fts_query = " OR ".join(f'"{word}"' for word in list(dict.fromkeys(words))[:24])
    try:
        commit = artifact_provenance.checkout_commit(REPO_ROOT)
        with closing(guidelines_search.open_index(expected_commit=commit)) as index:
            hits = guidelines_search.search(index, fts_query, raw=True, limit=24)
            for doc_id in matched:
                if doc_id in sources:
                    yield from _edition_passages(index, doc_id, fts_query, query, question, sources[doc_id])
    except (OSError, SubprocessError, sqlite3.Error):
        issues.add("index_unavailable")
        return
    except (ValueError, guidelines_search.NotAnIndex):
        issues.add("index_unverified")
        return
    for hit in hits:
        source = sources.get(hit.doc_id)
        if source is None or hit.from_snippet or len(hit.line) >= guidelines_search.MAX_LINE:
            continue
        if hit.doc_id in matched:
            continue  # The edition-specific search already ranked contiguous excerpts from this document.
        score = _score(hit.line, query, source.topic)
        if score > (0, 0):
            yield score, replace(source, section=f"Page {hit.page}").passage(hit.line)


def _repository_candidates(
    question: str, words: list[str], issues: set[str]
) -> Iterator[tuple[tuple[float, int], Passage]]:
    query = set(words)
    private_sources = output_root() / "practice-sources"
    if private_sources.is_symlink():
        issues.add("local_manifest_unavailable")
    elif private_sources.exists():
        yield from _manifest_candidates(private_sources, question, issues, verified_local=True)
    snapshot = practice_evidence_snapshot.snapshot_root()
    if snapshot.exists():
        yield from _manifest_candidates(snapshot, question, issues, public_snapshot=True)
    try:
        catalog, _, catalog_problems = guidelines_catalog.parse_catalog(
            _read(REPO_ROOT, "reference/guidelines-catalog.md")
        )
        registry = guidelines_currency.parse_registry(_read(REPO_ROOT, "reference/guidelines-currency.md"))
        if catalog_problems or registry.problems:
            raise ValueError("catalog or currency registry is invalid")
    except (OSError, RuntimeError, ValueError):
        issues.add("catalog_unavailable")
    else:
        yield from _index_passages(question, words, catalog, registry, issues)

    try:
        entries, problems = coverage_registry.parse_registry(_read(REPO_ROOT, "reference/thresholds/coverage.md"))
        if problems:
            raise ValueError("coverage registry is invalid")
    except (OSError, RuntimeError, ValueError):
        issues.add("coverage_unavailable")
        return
    for entry in entries:
        score = _score(entry.topic, query)
        if score == (0, 0) or entry.state not in {"sheet", "unread"}:
            continue
        path = f"reference/thresholds/{entry.artifact}"
        if entry.state == "sheet":
            try:
                _read(REPO_ROOT, path)
            except (OSError, RuntimeError, ValueError):
                issues.add("threshold_sheet_unavailable")
                continue
        else:
            path = "reference/thresholds/coverage.md"
        source = Source(
            path, entry.topic, f"Coverage registry line {entry.line}", "", False,
            entry.topic, "", "locator_only",
        )
        yield score, source.passage(f"Threshold coverage for {entry.topic}: {entry.state}.")


def _rank_default(
    candidates: list[tuple[tuple[float, int], Passage]], request: str,
) -> list[tuple[tuple[float, int], Passage]]:
    ranked = heapq.nlargest(MAX_PASSAGES, candidates, key=lambda candidate: (candidate[1]["primary"], candidate[0]))
    terms = {word for word in _words(request) if len(word) >= 4 and not word.isdecimal()}
    heading_documents: dict[str, set[str]] = {}
    witnesses: list[tuple[tuple[float, int], Passage, set[str], int]] = []
    for score, passage in candidates:
        if not passage["primary"]:
            continue
        headings = terms.intersection(_words(f"{passage['title']} {passage['section']}"))
        for word in headings:
            heading_documents.setdefault(word, set()).add(_document_url(passage["url"]))
        excerpt = terms.intersection(_words(passage["text"]))
        if len(excerpt) >= 2 and headings & excerpt:
            witnesses.append((score, passage, headings & excerpt, len(excerpt)))
    distinct = {word for word, documents in heading_documents.items() if len(documents) == 1}
    grounded = [(score, passage, len(anchors & distinct), overlap)
                for score, passage, anchors, overlap in witnesses if anchors & distinct]
    selected = {passage["id"] for _, passage in ranked}
    if grounded and not any(passage["id"] in selected for _, passage, _, _ in grounded):
        score, passage, _, _ = max(grounded, key=lambda row: (row[2], row[3], row[0]))
        ranked[-1:] = [(score, passage)]
    return ranked


def _publisher_target(question: str, scope: LocatorScope, absences: tuple[str, ...]) -> str | None:
    from practice_cdc_sources import DOCUMENTS
    from practice_publisher_lookup import APPROVED_URLS

    matched = {_document_url(rule.locator["url"]) for rule in scope.matches if not rule.index_document}
    if scope.matches:
        url = next(iter(matched)) if len(matched) == 1 else None
        return url if url in APPROVED_URLS else None
    if scope.routed_urls or scope.issuer_hosts != {"cdc.gov"}:
        return None
    generic = {"cdc", "clinical", "guidance", "management", "recommendation", "recommendations", "treatment"}
    terms = set(_words(question)) - generic
    candidates = sorted(
        (len(terms.intersection(_words(f"{title} {topic}"))), url)
        for url, (title, topic, _) in DOCUMENTS.items() if not contradicts_context(absences, title)
    )
    if not candidates:
        return None
    score, url = candidates[-1]
    return url if score >= 2 and (len(candidates) == 1 or score > candidates[-2][0]) else None


def _publisher_candidates(
    question: str, url: str, scope: LocatorScope, absences: tuple[str, ...], issues: set[str],
    lookup: PublisherLookup | None,
) -> list[tuple[tuple[float, int], Passage]]:
    from practice_publisher_lookup import CACHE_NAME, USPSTF_STATEMENTS, document_path

    cache = lookup.root if lookup else output_root() / CACHE_NAME
    root = document_path(cache, url)

    def read() -> list[tuple[tuple[float, int], Passage]]:
        if cache.parent.is_symlink() or cache.is_symlink() or root.is_symlink() or not root.is_dir():
            return []
        summary = url in USPSTF_STATEMENTS
        return [candidate for candidate in _manifest_candidates(
            root, question, issues, public_snapshot=summary, verified_local=not summary, publisher_url=url,
        ) if _in_locator_scope(candidate[1], scope)
            and not contradicts_context(absences, candidate[1]["title"], candidate[1]["section"])]

    cached = read()
    if not cached and lookup is not None:
        acquired = lookup.acquire(url)
        if acquired:
            cached = read()
        elif acquired is False:
            issues.add("approved_publisher_lookup_unavailable")
    return cached


def retrieve(question: str, source_root: Path | None = None, *, publisher_lookup: PublisherLookup | None = None) -> Retrieval:
    """Return excerpts scoped to a question and any access issues observed."""
    question = question[:MAX_QUESTION_CHARS]
    words = _words(question)
    scope = _official_locators(question, use_topics=source_root is None) if words else LocatorScope()
    issues: set[str] = set()
    if not words:
        candidates: Iterator[tuple[tuple[float, int], Passage]] = iter(())
    elif source_root is None:
        candidates = _repository_candidates(question, words, issues)
    else:
        candidates = _manifest_candidates(source_root, question, issues)
    absences = absent_context(question)
    scoped = (candidate for candidate in candidates if _in_locator_scope(candidate[1], scope) and (
        not candidate[1]["primary"] or not contradicts_context(absences, candidate[1]["title"], candidate[1]["section"])
    ))
    if source_root is None:
        request = re.split(r"(?<=[.!?])\s+|\n+", question.strip())[-1]
        available = list(scoped)
        target = _publisher_target(question, scope, absences) if words else None
        recovered = _publisher_candidates(question, target, scope, absences, issues, publisher_lookup) if (
            target and not any(p["primary"] and _document_url(p["url"]) == target for _, p in available)
        ) else []
        ranked = _rank_default(available + recovered, request)
        if recovered and not any(p["url"] == target for _, p in ranked):
            ranked[-1:] = _rank_default(recovered, request)[:1]
    else:
        ranked = heapq.nlargest(MAX_PASSAGES, scoped, key=lambda candidate: (candidate[1]["primary"], candidate[0]))
    passages = [passage for _, passage in ranked]
    if scope.issuer_hosts and not any(passage["primary"] for passage in passages):
        issues.add("requested_issuer_evidence_unavailable")
    if any(passage["primary"] for passage in passages):
        status: Status = "primary_evidence"
    elif passages or scope.matches:
        status = "locator_only"
    elif issues:
        status = "access_failure"
    else:
        status = "no_match"
    result: Retrieval = {"status": status, "passages": passages, "issues": sorted(issues)}
    if scope.matches:
        result["locators"] = [match.locator for match in scope.matches]
    return result
