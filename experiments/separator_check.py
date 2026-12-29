"""A paired lexical experiment on constructed notes from the authorized DEV kit."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import re
import sys


def inputs(root):
    # Only DEV records and the distributed scoring modules enter this check.
    refs = {
        "cases/cohort_dev.json": "b60c2343044ec835e3b3bb51a7f5d5a96160dad042f50fc7827b3a4a51317b15",
        "harness/score_submission.py": "87a7bb194ac95ed530c43556682e4fa27e514b4449929d48287996a217b236d1",
        "harness/grounding.py": "49c6c6e157efe7f7cedc6e2cac803c68a4d9c65912c90d035f78a72c7db21e08",
        "harness/comprehension.py": "da0a89358e790017416b97670351f54bbfeded4d7c00f5ed8cea98e8aa8f3113",
        "harness/score_comprehension.py": "a4f68c8726ec48b0f775715a322c4b185737851a25f0cf561ecc6a087f429fa8",
    }
    for name, digest in refs.items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
            raise ValueError("Kit version differs: " + name)
    rows = json.loads((root/"cases/cohort_dev.json").read_bytes())["cases"]
    cases = {r["case_id"]: r for r in rows}
    if len(cases) != len(rows) or len(cases) != 600:
        raise ValueError("Unexpected development cohort")
    sys.path.insert(0, str((root/"harness").resolve()))
    scorer = importlib.import_module("score_submission")
    if Path(scorer.__file__).resolve() != (root/"harness/score_submission.py").resolve():
        raise ValueError("Unexpected scorer")
    return cases, scorer


def paired(case):
    model = case["model_output"]
    head = (f"{model['verdict']} probability {model['dementia_probability']} "
            f"confidence {model['confidence']}. ")
    head += " ".join(f"{a['field']} {a['direction']}." for a in case["attributions"][:5])
    words = []
    for part in case["record_text"].split("\n\n"):
        if "Reported absent:" in part:
            suffix = part.split("Reported absent:", 1)[1]
            words.extend(re.findall("[a-z]{2,}", suffix.lower()))
    # Normalize once, then vary the separator alone.
    return tuple(head + " Absent: " + sep.join(words) for sep in (" ", "--"))


def main(root):
    cases, scorer = inputs(root)
    ids = sorted(cases)
    pairs = {i: paired(cases[i]) for i in ids}
    if any(a != b.replace("--", " ") for a, b in pairs.values()):
        raise ValueError("The paired word sequences differ")
    for pair in pairs.values():
        for note in pair:
            capped, _, truncated = scorer.gr.truncate_note(note)
            if truncated or capped != note:
                raise ValueError("A note would change under the word cap")
    print("DEV only. Constructed notes:", len(ids), "changed:", sum(a != b for a, b in pairs.values()))
    for size in (20000, len(ids)*(len(ids)-1)//2):
        scores = []
        for j in (0, 1):
            notes = {i: pairs[i][j] for i in ids}
            result = scorer.sensitivity(ids, notes, cases, seed=20260808, n_pairs=size)
            if result["n_pairs"] != size or result["spearman"] is None:
                raise ValueError("Incomplete lexical comparison")
            scores.append(result["spearman"])
        print(size, "pairs. Space, hyphens, difference of reported correlations:",
              *scores, round(scores[1]-scores[0], 4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("devkit", type=Path, help="Local organizer kit with cases/ and harness/")
    main(parser.parse_args().devkit)
