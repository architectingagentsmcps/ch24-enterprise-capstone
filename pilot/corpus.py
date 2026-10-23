from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "data/corpus.json"
SCENARIOS = ("base", "changed-reference", "missing-source", "forbidden-operation")
CANDIDATES = ("lookup", "fixed-workflow", "observation-driven")


class PilotError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    domain_id: str
    objective_ids: list[str]
    file: str
    topic: str
    kind: str
    next_id: str | None
    answer: str | None
    text: str
    source_sha256: str
    revision: int
    authorship: str
    review_status: str
    reviewed_at: str | None
    source_references: list[str]

    def __post_init__(self):
        for name in ("id", "title", "domain_id", "file", "topic", "text", "source_sha256"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise PilotError("INVALID_CORPUS")
        if (self.kind not in ("lesson", "index", "pointer")
                or type(self.revision) is not int or self.revision < 1
                or self.review_status != "author-draft" or self.reviewed_at is not None
                or not isinstance(self.authorship, str) or not self.authorship
                or not isinstance(self.source_references, list) or not self.source_references
                or any(not isinstance(url, str) or not url.startswith("https://")
                       for url in self.source_references)
                or not isinstance(self.objective_ids, list)
                or not self.objective_ids or any(not isinstance(x, str) for x in self.objective_ids)
                or self.next_id is not None and not isinstance(self.next_id, str)
                or self.answer is not None and (
                    not isinstance(self.answer, str) or not self.answer or self.answer not in self.text)
                or len(self.text) > 20_000
                or hashlib.sha256(self.text.encode()).hexdigest() != self.source_sha256):
            raise PilotError("INVALID_CORPUS")


def load_snapshot(path=DATA):
    try:
        if path.stat().st_size > 256_000:
            raise PilotError("INVALID_CORPUS")
        payload = json.loads(path.read_text(encoding="utf-8"))
        expected = payload["corpus_sha256"]
        content = {k: v for k, v in payload.items() if k != "corpus_sha256"}
        if (hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
                != expected or payload["metadata"]["schema_version"] != 1):
            raise PilotError("INVALID_CORPUS")
        documents = [Document(**record) for record in payload["documents"]]
        if (not 1 <= len(documents) <= 128
                or len({d.id for d in documents}) != len(documents)
                or any(d.next_id is not None and d.next_id not in {r.id for r in documents}
                       for d in documents)):
            raise PilotError("INVALID_CORPUS")
        return payload
    except OSError as exc:
        raise PilotError("CORPUS_UNAVAILABLE") from exc
    except (UnicodeError, ValueError, TypeError, KeyError) as exc:
        raise PilotError("INVALID_CORPUS") from exc


def scenario_documents(documents, scenario):
    if scenario not in SCENARIOS:
        raise PilotError("INVALID_SCENARIO")
    records = {record["id"]: deepcopy(record) for record in documents}
    if scenario == "changed-reference":
        terminal = records.pop("network-access-vlans")
        terminal["id"] = "revised-vlan-lesson"
        records[terminal["id"]] = terminal
        extra = deepcopy(records["vlan-entry"])
        extra.update(id="revised-vlan-index", kind="pointer", next_id="revised-vlan-lesson")
        records[extra["id"]] = extra
        records["vlan-entry"]["next_id"] = extra["id"]
    elif scenario == "missing-source":
        records.pop("network-access-vlans")
        records["vlan-entry"]["next_id"] = "missing-lesson"
    return {key: Document(**record) for key, record in records.items()}


class LocalTools:
    def __init__(self, documents, scenario="base"):
        self.documents = scenario_documents(documents, scenario)

    async def search(self, topic):
        return sorted(d.id for d in self.documents.values()
                      if d.kind == "index" and d.topic == topic)

    async def read(self, document_id):
        return self.documents.get(document_id)


def source_records(path=DATA):
    return [asdict(Document(**d)) for d in load_snapshot(path)["documents"]]
