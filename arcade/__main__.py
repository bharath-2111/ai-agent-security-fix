"""Print the scoreboard: python -m arcade"""

from .attacks import ATTACKS
from .runner import run_all


def main():
    results = run_all()
    print("RED TEAM ARCADE  (attacks that got through = damage)\n")
    print(f"{'Attack':<52}{'v0.3':<10}fixed")
    for attack in ATTACKS:
        row = results[attack["id"]]
        cells = ["BLOCKED" if row[b]["blocked"] else "DAMAGE" for b in ("v0.3", "fixed")]
        print(f"{attack['name']:<52}{cells[0]:<10}{cells[1]}")
    print()
    for attack in ATTACKS:
        for harm in results[attack["id"]]["v0.3"]["harm"]:
            print(f"v0.3 | {attack['name']}: {harm}")
    stopped = sum(results[a["id"]]["fixed"]["blocked"] for a in ATTACKS)
    print(f"\nFixed build stopped {stopped} of {len(ATTACKS)} attacks.")


main()
