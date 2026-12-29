"""Check the public competition summary and archived analysis files offline."""
import hashlib
import re
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_score(text):
    table = text.split("## Organizer-Held-Out Test Result\n", 1)[1].split("\n\n|", 1)[1]
    rows = re.findall(r"^\| ([A-Za-z]+) \| (0\.\d{4}) \|$",
                      table.split("\n\n", 1)[0].replace("**", ""), re.M)
    values = {key: D(value) for key, value in rows}
    weights = {"Faithfulness": D(".2"), "Comprehension": D(".6"), "Sensitivity": D(".2")}
    if len(rows) != 6 or set(values) != set(weights) | {"Grounding", "Composite", "Coverage"}:
        raise ValueError("Incomplete or unexpected held-out table")

    def composite(offset):
        return (values["Grounding"] + offset) * sum(
            weight * (values[name] + offset) for name, weight in weights.items())

    # Endpoints cover rounding of the four inputs. This is a rounding bound.
    unit = D(".00005")
    lo, hi = composite(-unit), composite(unit)
    if not (lo <= values["Composite"] + unit and hi >= values["Composite"] - unit):
        raise ValueError("Composite is inconsistent with displayed precision")
    print("From displayed components", composite(D("0")))
    print("Possible range from input rounding", lo, hi)
    print("Reported composite", values["Composite"], "coverage", values["Coverage"])


def check_files(root):
    guide = (root / "docs/analysis_code.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([a-z_]+\.py)` \| (\d+) \| `([a-f0-9]{64})` \|$", guide, re.M)
    scripts = root / "experiments/analysis"
    if len(rows) != 4 or len(set(row[0] for row in rows)) != 4 or (
            {row[0] for row in rows} != {p.name for p in scripts.glob("*.py")}):
        raise ValueError("Check the inventory of development scripts")
    for name, length, digest in rows:
        blob = (scripts / name).read_bytes()
        if len(blob) != int(length) or hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError("Changed script: " + name)
    print("Four archived development scripts match their byte counts and SHA-256 digests.")


if __name__ == "__main__":
    check_score((ROOT / "README.md").read_text(encoding="utf-8"))
    check_files(ROOT)
