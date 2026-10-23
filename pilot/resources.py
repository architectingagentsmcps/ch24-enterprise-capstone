from .capabilities import lesson_result


def course_catalog(store):
    snapshot = store.snapshot()
    return {"exam_version": snapshot["metadata"]["exam_version"],
            "corpus_sha256": snapshot["metadata"]["corpus_sha256"],
            "review_status": "author-draft",
            "documents": [{"id": row["id"], "title": row["title"],
                           "source_sha256": row["source_sha256"]}
                          for row in snapshot["documents"] if row["kind"] == "lesson"]}


def quiz_resource(store):
    return {"exam_version": store.snapshot()["metadata"]["exam_version"],
            "kind": "Original worked practice including answer rationales",
            "practice": lesson_result(store, "network-access-vlans", practice=True)}
