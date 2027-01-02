"""
ssb_practice.py
Daily SSB practice: WAT words and SRT situations, each with one sample answer. No tips and no advice on how to answer.

The questions are in ssb_practice.json: edit it freely, one {"q": ..., "a": ...} per line. ssb-practice-log.json records what was
posted, so nothing repeats until the list runs out. When it runs low, Gemini is asked for new ones and they are added to the file.
The question left for the comments is always the first one of the next reel, so that reel answers it.
"""
import datetime
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
BANK = os.path.join(ROOT, "ssb_practice.json")
LOG = "ssb-practice-log.json"
KINDS = {"WAT": {"name": "Word Association Test", "per_reel": 4, "think": 3.6, "max_q": 1, "max_a": 10},
         "SRT": {"name": "Situation Reaction Test", "per_reel": 2, "think": 5.0, "max_q": 20, "max_a": 26}}
# words that would turn practice into advice or a verdict
ADVICE = re.compile(r"\b(tips?|tricks?|should|must|never write|avoid|better answer|best answer|weak answer|strong answer|psychologists?|assessors?|olqs?|officer.like|recommended|lecturette|how to (?:write|answer|crack|clear))\b", re.I)


def _read(path, empty):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return empty


def _save_bank(bank):
    rows = [f' "{k}": [\n' + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in v) + "\n ]" for k, v in bank.items()]
    with open(BANK + ".part", "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(rows) + "\n}\n")
    os.replace(BANK + ".part", BANK)


def _new_ones(kind, have, ask):
    """Up to 20 new questions from Gemini that pass the checks."""
    from reel_script import english_only
    k = KINDS[kind]
    what = ("one single common English word in capitals, as in a Word Association Test", "one natural, positive sentence of 4 to 9 words that uses the idea of the word and states a fact or an action") if kind == "WAT" else \
           ("an everyday situation of 10 to 18 words, starting with 'He was' or 'He saw', as in a Situation Reaction Test", "what he did: 12 to 24 words, past tense, starting with 'He', practical, lawful and safe (correct first aid, call 112 in an emergency)")
    got = ask(f"Make 20 new practice questions for the {k['name']}. \"q\": {what[0]}. \"a\": {what[1]}. Simple Indian English. No advice, no 'should' or 'must', no politics, no religion. "
              f"Don't repeat: {', '.join(x['q'] for x in have)[-3500:]}\nAnswer only JSON: [{{\"q\":\"...\",\"a\":\"...\"}}]", as_json=True)
    got = got.get("questions") if isinstance(got, dict) else got
    seen, out = {x["q"].lower() for x in have}, []
    for x in got if isinstance(got, list) else []:
        q, a = (str(x.get(f, "")).strip() for f in ("q", "a")) if isinstance(x, dict) else ("", "")
        if q and a and q.lower() not in seen and len(q.split()) <= k["max_q"] and len(a.split()) <= k["max_a"] and english_only(q + " " + a) and not ADVICE.search(q + " " + a):
            out.append({"q": q.upper() if kind == "WAT" else q, "a": a})
            seen.add(q.lower())
    return out


def pick(kind, ask=None):
    """(questions for this reel, the one for the comments). Unused first, then the ones posted longest ago."""
    bank, n = _read(BANK, {}), KINDS[kind]["per_reel"]
    last = {}
    for day, e in enumerate(_read(LOG, [])):
        for q in e.get("questions", []):
            last[q] = day
    rows = bank.get(kind, [])
    if ask and sum(x["q"] not in last for x in rows) <= 2 * n:
        new = _new_ones(kind, rows, ask)
        if new:
            print(f"  {len(new)} new {kind} questions added to ssb_practice.json")
            bank[kind] = rows = rows + new
            _save_bank(bank)
    rows = sorted(rows, key=lambda x: last.get(x["q"], -1))
    if len(rows) <= n:
        raise RuntimeError(f"ssb_practice.json needs more than {n} {kind} questions")
    return rows[:n], rows[n]


def log(kind, questions, num):
    entries = _read(LOG, [])
    entries.append({"date": datetime.date.today().isoformat(), "kind": kind, "questions": questions, "post_num": num})
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(entries[-400:], f, indent=1, ensure_ascii=False)
