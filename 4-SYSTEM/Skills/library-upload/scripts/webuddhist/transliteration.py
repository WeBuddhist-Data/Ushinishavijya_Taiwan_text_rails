"""Transliterations (phonetics, romanisations …) of root texts on one library environment.

  transliteration   $TRANSLITERATIONS (default 1-SOURCES/Transliteration)
                    file_type: transliteration, script: <ISO 15924>, transliteration_of: <root note>

The library stores a transliteration as an EDITION of its root's text:

  POST /v2/texts/{root text}/editions
       {"metadata": {"type": "transliteration", "script": "Latn", "source": …},
        "content": …, "segmentation": …, "transliteration_of": {"edition_id": <root edition>}}

Each segment's reference must name a segment of the root edition: the note's block ids are the
root's, so every block lines up with the root block of the same id. The transclusions above the
blocks are for the editor only; the parser leaves them out. There is no text, table of contents
or alignment of its own. `GET /v2/editions/{root edition}/transliterations` lists them, and
`transliteration_of.stale` turns true when the root's content changes afterwards; after checking,
`POST /v2/editions/{id}/transliteration/confirm` clears it.

`phonetics_for` (who it is written for: english, french …) is stored and returned as given. Like `script`, it is set only at creation (there is no PATCH of edition metadata).
Fields an environment's API does not have are not sent; the plan says so. The edition id goes to the ledger 4-SYSTEM/ledgers/<env>/transliterations.json
and, on the frontmatter environment only, into the note's empty `edition_id`.

States (a note can have several):
  ok                  everything matches the note
  new                 not on this environment                                -> push
  root-not-on-env     the root text (or its edition) is not on this environment -> push the root first
  refs-not-in-root    a block id names no segment of the root edition          -> fix the note
  duplicate           the root already has a transliteration with this script and this exact
                      content (another note, or one made outside the vault): not created twice
  content-patchable   content differs and can be patched in place, every boundary kept -> update --only content
  resegment-needed    boundaries differ                                         -> replace (developer only)
  stale               the root's content changed after this was made           -> check, then update --only confirm
  script-differs / phonetics_for-differs / root-differs   set only at creation                         -> ask a developer
  yigchungs|durchens|footnotes-missing / -differs / -extra                    -> push / update --only <kind>
  gone                an edition id is recorded but the environment does not have it
  waiting-for-root    deleted so that the root can be re-segmented, which has not happened yet -> text replace, then push
  maps-missing        created again, but the old -> new id maps are not written yet            -> push
  blocked             the linter or parser refused the note (reason quoted)

Delete and create again (developer only; SKILL.md, "Re-segmenting a root that has transliterations"):
the library refuses to re-segment a root while it has transliteration editions, so `delete --only edition`
saves and deletes them, the root is re-segmented, and `push` creates them again with NEW edition ids and
writes the id maps. The steps are translit.py's, shared by both note formats.
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import frontmatter as FM
from . import payloads
from . import text as T
from . import translit as P
from .api import ApiError, items
from .ledger import Ledger
from .plan import NotePlan, Step
from .vault import FRONTMATTER_ENV, VAULT, rel

ANNOTATIONS = ("yigchungs", "durchens", "footnotes")
FIX = {
    "new": "push", "root-not-on-env": "push the root text to this environment first",
    "refs-not-in-root": "fix the note: its block ids must be the root's",
    "duplicate": "nothing to send: already on the root (check the edition named)",
    "content-patchable": "update --only content",
    "resegment-needed": "replace (developer only: every segment gets a new id, the edition id stays)",
    "stale": "check the note against the changed root, then update --only confirm",
    "script-differs": "set only at creation: ask a developer",
    "phonetics_for-differs": "set only at creation (no edition metadata PATCH): ask a developer",
    "root-differs": "set only at creation: ask a developer",
    "gone": "check by hand (verify)", "blocked": "fix the note",
    "types-differ": "harmless as it is",
    "waiting-for-root": "re-segment the root (text replace), then push: it is missing until then",
    "maps-missing": "push (created again, but the old -> new id maps are not written yet)",
}
for _a in ANNOTATIONS:
    FIX[f"{_a}-missing"] = f"push --only {_a}"
    FIX[f"{_a}-differs"] = f"update --only {_a}"
    FIX[f"{_a}-extra"] = f"update --only {_a} (ask first)"
NO_WRITE = ("blocked", "gone", "root-not-on-env", "waiting-for-root", "refs-not-in-root", "duplicate", "script-differs", "root-differs")

NO_REPLACE = NO_WRITE + ("new", "maps-missing")


@dataclass
class Ctx(T.Ctx):
    roots: object = None                         # the texts ledger: where the roots' ids are
    edition_fields: set | None = None            # EditionInput fields this environment's API accepts

    @property
    def root_ledger(self):                       # the name translit.py knows it by
        return self.roots


def edition_fields(client):
    try:
        spec = client.get("/openapi.json")
        return set(spec["components"]["schemas"]["EditionInput"]["properties"])
    except (ApiError, KeyError, TypeError):
        return None


# ------------------------------------------------------------------ items

def _root_note(fm, path: Path) -> Path | None:
    v = str(fm.get("transliteration_of") or "").strip().strip("'\"")
    m = T.LINK_RE.search(v)
    v = (m.group(1) if m else v).strip()
    if not v:
        return None
    for base in (VAULT, path.parent):
        p = base / v
        p = p if p.suffix == ".md" else p.with_name(p.name + ".md")
        if p.is_file():
            return p
    return None


def build(path, keep_edits=False):
    path = Path(path).resolve()
    it = T.Item(kind="transliteration", path=path, key=rel(path))
    try:
        it.fm = FM.read(path)
    except Exception:  # noqa: BLE001
        return None
    if str(it.fm.get("file_type") or "").strip() != "transliteration":
        return None
    it.root_path = _root_note(it.fm, path)
    if not it.root_path:
        it.flags["blocked"] = f"transliteration_of {it.fm.get('transliteration_of')!r} does not point at a note"
        return it
    it.root_key = rel(it.root_path)
    try:
        it.p = payloads.build(path, "text", keep_edits=keep_edits)
    except payloads.BuildError as exc:
        it.flags["blocked"] = str(exc)
    return it


def _script(it):
    return str((it.p.get("edition") or {}).get("metadata", {}).get("script") or "")


def _root_ids(ctx, it):
    """(root text id, root edition id) on this environment, from the texts ledger, else the root's
    frontmatter; only if the environment has that text and edition."""
    e = ctx.roots.get(it.root_key) or {}
    ids = {k: e.get(k) for k in ("text_id", "edition_id")} if e.get("text_id") else {}
    if not ids:
        try:
            ids = FM.ids(it.root_path)
        except Exception:  # noqa: BLE001
            ids = {}
    tid, eid = ids.get("text_id"), ids.get("edition_id")
    if not tid or not eid:
        return None
    t = ctx.client.get_or_none(f"/v2/texts/{tid}")
    if not t or eid not in (t.get("editions") or []):
        return None
    return tid, eid


def _recreating(it, ctx) -> dict:
    """The ledger's record of an edition deleted to be created again ({} when there is none)."""
    rec = (ctx.ledger.get(it.key) or {}).get("recreating") or {}
    return rec if rec.get("deleted") else {}


def _fetch(it, ctx):
    c = ctx.client
    e = ctx.ledger.get(it.key) or {}
    eid = e.get("edition_id")
    it.id_source = "ledger" if eid else None
    rec = _recreating(it, ctx)
    if not eid and ctx.env.name == FRONTMATTER_ENV and not rec:   # (after a delete it still holds the deleted id)
        eid = FM.ids(it.path).get("edition_id")
        it.id_source = "frontmatter" if eid else None
    if eid:
        it.ids["edition_id"] = eid
    it.root_ids = _root_ids(ctx, it) if it.root_path else None
    if it.root_ids:
        it.ids["text_id"] = it.root_ids[0]
        it.root_live_refs = [str(s.get("reference")) for s in T._segments(c, it.root_ids[1])]
    if eid:
        it.live_meta = c.get_or_none(f"/v2/editions/{eid}")
        if it.live_meta is None:
            return
        it.live_content = c.get(f"/v2/editions/{eid}/content")
        it.live_segs = T._segments(c, eid)
        it.live_ann = {"toc": None}
        for a in ANNOTATIONS:
            if a in ctx.unsupported:
                it.live_ann[a] = None
                continue
            try:
                it.live_ann[a] = items(c.get(f"/v2/editions/{eid}/{a}"))
            except ApiError as exc:
                if exc.status not in (404, 405):
                    raise
                ctx.unsupported.add(a)
                it.live_ann[a] = None
    elif it.root_ids and it.p.get("edition"):
        # Not recorded here: is the same transliteration already on the root?
        # Two languages' phonetics can be identical (e.g. en and vi): `phonetics_for` tells them apart.
        content = it.p["edition"]["content"]
        pf = str(it.p["edition"].get("metadata", {}).get("phonetics_for") or "")
        for ed in items(c.get(f"/v2/editions/{it.root_ids[1]}/transliterations?script={_script(it)}")):
            if (ed.get("phonetics_for") or "") != pf:
                continue
            if c.get(f"/v2/editions/{ed['id']}/content") == content:
                it.twin_id = ed["id"]
                it.flags["duplicate"] = (f"the root edition {it.root_ids[1]} already has transliteration "
                                         f"{ed['id']} ({_script(it)}, phonetics_for {pf!r}) with exactly this content")
                break


def _classify(it, ctx):
    f = it.flags
    if "blocked" in f or "waiting-for-root" in f:
        return
    if not it.root_ids:
        f["root-not-on-env"] = f"{it.root_key} has no text and edition on {ctx.env.name}"
        return
    refs = [str(s.get("reference")) for s in it.p["edition"]["segmentation"]["segments"]]
    missing = [r for r in refs if r not in set(it.root_live_refs or [])]
    if not it.root_live_refs and ctx.no_segmentation:
        missing = []   # the root was pushed without segments; this edition goes without them too
    elif not it.root_live_refs and not it.edition_id:
        f["refs-not-in-root"] = (f"the root edition on {ctx.env.name} has no segments yet (pushed with "
                                 "--no-segmentation): push this with --no-segmentation too, or segment the root first")
        missing = []
    if missing:
        f["refs-not-in-root"] = (f"{len(missing)} block id(s) are not segments of the root edition on "
                                 f"{ctx.env.name}: {', '.join(missing[:8])}")
    if "duplicate" in f:
        return
    if not it.edition_id:
        f["new"] = f"{len(refs)} segments, script {_script(it)}"
        return
    if getattr(it, "live_meta", None) is None:
        f["gone"] = f"edition {it.edition_id} is recorded but not on {ctx.env.name}"
        return
    m = it.live_meta
    if m.get("type") != "transliteration":
        f["gone"] = f"edition {it.edition_id} is a {m.get('type')!r} edition, not a transliteration"
        return
    if (m.get("script") or "") != _script(it):
        f["script-differs"] = f"{m.get('script')!r} on {ctx.env.name}, {_script(it)!r} in the note"
    want_pf = str(it.p["edition"].get("metadata", {}).get("phonetics_for") or "")
    if (ctx.edition_fields is None or "phonetics_for" in ctx.edition_fields) and (m.get("phonetics_for") or "") != want_pf:
        f["phonetics_for-differs"] = f"{m.get('phonetics_for')!r} on {ctx.env.name}, {want_pf!r} in the note"
    src = m.get("transliteration_of") or {}
    if src.get("edition_id") != it.root_ids[1]:
        f["root-differs"] = f"renders {src.get('edition_id')}, the root's edition is {it.root_ids[1]}"
    state, detail = T._compare_edition(it)
    if state != "ok":
        f[state] = detail
    if state in ("ok", "refs-renumbered"):
        T._compare_annotations(it)
    if src.get("stale"):
        f["stale"] = "the root's content changed after this transliteration was made"
    rec = _recreating(it, ctx)
    if rec:
        f["maps-missing"] = (f"created again as {it.edition_id}; the maps from {rec['old_edition_id']} are not "
                             "written yet")
    if not f:
        f["ok"] = ""


def collect(paths):
    return T.collect("transliteration", paths)


def _check_waiting(states, ctx):
    """A deleted edition may only be created again after its root is re-segmented: back earlier, it would block
    the root again. One root at a time: its note is linted and parsed for this, always into the same folder."""
    roots = {}
    for it in states:
        rec = _recreating(it, ctx)
        if not rec or it.edition_id or not it.root_ids:
            continue
        if it.root_path not in roots:
            roots[it.root_path] = P._root_needs_reseg(it.root_path, ctx)
        why = roots[it.root_path] or (None if it.root_live_refs else "it has no segments")
        if why:
            it.flags["waiting-for-root"] = (f"edition {rec['old_edition_id']} is deleted, and the root is not "
                                            f"re-segmented yet ({why})")


def assess_all(paths, ctx, progress=True, keep_edits=False):
    files = collect(paths)
    tty = progress and sys.stderr.isatty()
    with ThreadPoolExecutor(4) as ex:
        built = [it for it in ex.map(lambda p: build(p, keep_edits), files) if it is not None]

    def fetch(it):
        try:
            _fetch(it, ctx)
        except ApiError as exc:
            it.flags["gone"] = f"cannot read from {ctx.env.name}: {exc}"
        return it

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(fetch, built))
    if tty:
        print("\r" + " " * 70 + "\r", end="", file=sys.stderr)
    _check_waiting(built, ctx)
    for it in built:
        _classify(it, ctx)
    return built


# ------------------------------------------------------------------ sending

def edition_body(it, ctx):
    """-> (body, fields not sent because this environment's API lacks them)."""
    ed = it.p["edition"]
    meta = dict(ed.get("metadata") or {})
    meta["type"] = "transliteration"
    allowed = ctx.edition_fields
    dropped = sorted(k for k in meta if allowed is not None and k not in allowed)
    meta = {k: v for k, v in meta.items() if k not in dropped and v not in (None, "")}
    body = {"metadata": meta, "content": ed["content"], "segmentation": ed["segmentation"],
            "transliteration_of": {"edition_id": it.root_ids[1]}}
    if ctx.no_segmentation:
        body.pop("segmentation")
    return body, dropped


def _record_edition(it, ctx, eid):
    """The id to the ledger and the frontmatter; an id this tool deleted itself may be replaced by its successor."""
    rec = _recreating(it, ctx)
    return T._record(it, ctx, supersedes={"edition_id": {rec["old_edition_id"]}} if rec else None, edition_id=eid,
                     root_text_id=it.root_ids[0], transliteration_of_edition_id=it.root_ids[1], script=_script(it),
                     note=it.key)


def _take_up(it, ctx):
    """A POST that timed out after the library had stored the edition: record that one, never send twice."""
    want = T._shape(it.p["edition"]["segmentation"]["segments"])
    if T._shape(T._segments(ctx.client, it.twin_id)) != want:
        raise ApiError(f"edition {it.twin_id} has this content but other segments: check by hand")
    it.ids["edition_id"] = it.twin_id
    return f"edition {it.twin_id} taken up" + _record_edition(it, ctx, it.twin_id)


def _write_id_maps(it, ctx):
    it.body, it.segments = it.p["edition"], it.p["edition"]["segmentation"]["segments"]
    return P._write_id_maps(it, ctx)


def _post_edition(it, ctx):
    body, _ = edition_body(it, ctx)
    out = ctx.client.post(f"/v2/texts/{it.root_ids[0]}/editions", body, timeout=300)
    it.ids["edition_id"] = out["id"]
    msg = _record_edition(it, ctx, out["id"])
    back = ctx.client.get(f"/v2/editions/{out['id']}")
    if back.get("type") != "transliteration" or (back.get("transliteration_of") or {}).get("edition_id") != it.root_ids[1]:
        raise ApiError(f"edition {out['id']} was stored, but it does not read back as a transliteration of "
                       f"{it.root_ids[1]}")
    segs = T._segments(ctx.client, out["id"])
    if ctx.no_segmentation:
        if segs:
            raise ApiError(f"edition {out['id']} was stored without segments, but segments read back")
        T._record(it, ctx, segmentation_pending=time.strftime("%Y-%m-%d"))
        return f"edition {out['id']}, no segments (as asked)" + msg
    if T._shape(segs) != T._shape(body["segmentation"]["segments"]):
        raise ApiError(f"edition {out['id']} was stored, but its segments read back differ")
    return f"edition {out['id']}, {len(segs)} segments read back" + msg


def _confirm(it, ctx):
    out = ctx.client.post(f"/v2/editions/{it.edition_id}/transliteration/confirm", None)
    if (out.get("transliteration_of") or {}).get("stale"):
        raise ApiError("confirmed, but it still reads back as stale")
    T._record(it, ctx, confirmed=time.strftime("%Y-%m-%d"))
    return "no longer stale"


def _blocked(it):
    for flag in NO_WRITE:
        if flag in it.flags:
            return f"{flag}: {it.flags[flag]}"
    return None


def _not_sent_note(it, ctx):
    _, dropped = edition_body(it, ctx)
    if not dropped:
        return ""
    vals = ", ".join(f"{k}={it.p['edition']['metadata'].get(k)!r}" for k in dropped)
    return f"; NOT sent, {ctx.env.name}'s API has no such field: {vals}"


def plan_push(states, ctx, only):
    plans = []
    for it in states:
        f = it.flags
        p = NotePlan(title=it.title, link=it.link)
        p.problem = _blocked(it)
        again = _recreating(it, ctx)
        if again and "duplicate" in f and not (set(NO_WRITE) - {"duplicate"}) & set(f):
            p.problem = None
            if "edition" in only:
                p.steps.append(Step(f"record edition {it.twin_id}  (already on {ctx.env.name}, identical; nothing "
                                    "is sent)", lambda it=it: _take_up(it, ctx)))
        if p.problem and ("new" in f or "duplicate" in f or again):
            plans.append(p)
            continue
        if p.problem:
            continue
        new = "new" in f
        if new and "edition" in only:
            n = len(it.p["edition"]["segmentation"]["segments"])
            n = "no segmentation (--no-segmentation)" if ctx.no_segmentation else f"{n} segments"
            p.steps.append(Step(
                f"POST /v2/texts/{it.root_ids[0]}/editions  (transliteration, script {_script(it)}, {n}, "
                f"of root edition {it.root_ids[1]}{_not_sent_note(it, ctx)})",
                lambda it=it: _post_edition(it, ctx)))
        for a in ANNOTATIONS:
            if a in only and it.p.get(a) and a not in ctx.unsupported and (new or f"{a}-missing" in f):
                p.steps.append(Step(f"POST {a}  ({len(it.p[a])})", lambda it=it, a=a: T._post_annotations(it, ctx, a)))
        if again and "edition" in only and not ctx.no_segmentation:
            p.steps.append(Step("write the id maps  (old -> new segment ids, old -> new edition id; nothing is sent)",
                                lambda it=it: _write_id_maps(it, ctx)))
        if p.steps:
            plans.append(p)
    return plans


def plan_update(states, ctx, only):
    plans = []
    for it in states:
        f = it.flags
        todo = [k for k in ("content", *ANNOTATIONS, "confirm") if k in only and (
            (k == "content" and "content-patchable" in f) or (k == "confirm" and "stale" in f)
            or f"{k}-differs" in f or f"{k}-extra" in f)]
        if not todo:
            continue
        p = NotePlan(title=it.title, link=it.link)
        p.problem = _blocked(it)
        if "confirm" in todo and any(k in f for k in ("content-patchable", "resegment-needed")):
            p.problem = "stale, and the content differs from the note: bring the content in line first"
        if not p.problem:
            if "content" in todo:
                p.steps.append(Step(f"PATCH /v2/editions/{it.edition_id}/content × {len(it.ops)}  (in place)",
                                    lambda it=it: T._patch_content(it, ctx)))
            for a in ANNOTATIONS:
                if a in todo:
                    p.steps.append(Step(f"sync {a} on {it.edition_id}  (delete what differs, post what is missing)",
                                        lambda it=it, a=a: T._sync_annotations(it, ctx, a)))
            if "confirm" in todo:
                p.steps.append(Step(f"POST /v2/editions/{it.edition_id}/transliteration/confirm  (matches the root again)",
                                    lambda it=it: _confirm(it, ctx)))
        plans.append(p)
    return plans


def plan_replace(states, ctx):
    """Re-segment an edition in place (blocks added, removed or cut differently), with text.py's steps (Rule 5).
    The edition id stays, every segment gets a new id. Nothing renders a transliteration, so its own
    segmentation can be deleted while the root and the other transliterations stay as they are."""
    plans = []
    for it in states:
        f, p = it.flags, NotePlan(title=it.title, link=it.link)
        begun = bool((ctx.ledger.get(it.key) or {}).get("resegmenting"))
        bad = next((k for k in NO_REPLACE if k in f), None)
        if not bad and not begun and "resegment-needed" not in f and "segmentation-missing" not in f:
            continue
        eid = it.edition_id
        if bad:
            p.problem = f"{bad}: {f[bad]}"
        elif not ctx.dev:
            p.problem = "only a developer may re-segment a sent transliteration (--dev): every segment gets a new id"
        else:
            m = T.segment_map(it, ctx) if it.live_segs else None
            n = len(it.p["edition"]["segmentation"]["segments"])
            p.steps.append(Step("segment map + snapshot  ("
                                + (m["summary"] if m else "no live segmentation: the saved map is used") + ")",
                                lambda it=it: T._map_snapshot(it, ctx)))
            if it.live_segs:
                p.steps.append(Step(f"DELETE /v2/editions/{eid}/segmentation  ({len(it.live_segs)} segments)",
                                    lambda it=it: T._reseg_delete(it, ctx)))
            p.steps.append(Step(f"PATCH /v2/editions/{eid}/content  (one REPLACE of the whole content, if it differs)",
                                lambda it=it: T._reseg_content(it, ctx)))
            p.steps.append(Step(f"POST /v2/editions/{eid}/segmentation  ({n} segments)",
                                lambda it=it: T._reseg_post(it, ctx)))
            p.steps.append(Step("record the new segment ids in the map (old id -> new id)",
                                lambda it=it: T._map_new_ids(it, ctx)))
            p.steps.append(Step("PUT every dropped alignment again, if there was one",
                                lambda it=it: T._map_alignments(it, ctx)))
            for a in ANNOTATIONS:
                if it.p.get(a) or (getattr(it, "live_ann", None) or {}).get(a):
                    p.steps.append(Step(f"sync {a} on {eid}", lambda it=it, a=a: T._sync_annotations(it, ctx, a)))
            if "stale" in f:
                p.steps.append(Step(f"POST /v2/editions/{eid}/transliteration/confirm", lambda it=it: _confirm(it, ctx)))
        plans.append(p)
    return plans


def plan_delete(states, ctx, only):
    """`delete --only edition`: the first half of delete-and-create-again (developer only), with translit.py's
    checks and steps. All of a root's transliterations must be named, and the root must need it."""
    for it in states:
        if it.p.get("edition"):
            it.body, it.segments = it.p["edition"], it.p["edition"]["segmentation"]["segments"]
            it.script = _script(it)
            it.reader = it.p["edition"].get("metadata", {}).get("phonetics_for")
    return P.plan_delete(states, ctx, only)


def verify(states, ctx) -> list:
    out = []
    for it in states:
        probs = [f"{k}: {v}" for k, v in it.flags.items() if k != "ok"]
        if ctx.env.name == FRONTMATTER_ENV and it.id_source == "ledger":
            fm = FM.ids(it.path).get("edition_id")
            if fm and fm != it.edition_id:
                probs.append(f"frontmatter edition_id {fm} is not the ledger's {it.edition_id}")
        out.append((it, probs))
    return out
