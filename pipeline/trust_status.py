"""The trust page's table: every dataset in the inventory, with its status from cards/trust_notes.csv, or 'Not yet
checked' where no note has been written. Run from the repository root:  python3 pipeline/trust_status.py
"""
import csv

inv = list(csv.DictReader(open("data/inventory.csv", encoding="utf-8")))
notes = {r["id"]: r for r in csv.DictReader(open("cards/trust_notes.csv", encoding="utf-8"))}
assert set(notes) <= {r["id"] for r in inv}, set(notes) - {r["id"] for r in inv}
with open("data/trust_status.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "dataset", "publisher", "status", "checked", "note"])
    for r in inv:
        n = notes.get(r["id"])
        w.writerow([r["id"], r["dataset"], r["publisher"], n["status"] if n else "Not yet checked",
                    n["checked"] if n else "", n["note"] if n else "The check begins with this source's data card."])
print(len(inv), "datasets |", len(notes), "with notes")
