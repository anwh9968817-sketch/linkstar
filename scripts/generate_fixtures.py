"""Generate fixed, entirely synthetic M1 fixtures; no user files are read."""

import csv
import json
from pathlib import Path

from app.seed import demo_fixture

ROOT = Path(__file__).resolve().parents[1] / "fixtures/demo"


def write_csv(name, rows):
    with (ROOT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    fixture = demo_fixture()
    creators = [
        {**row, "categories": "|".join(row["categories"])}
        for kind, _, row in fixture
        if kind == "creator"
    ]
    write_csv("creators.csv", creators)
    write_csv(
        "creators-missing-language.csv",
        [{k: v for k, v in row.items() if k != "language"} for row in creators],
    )
    write_csv("creators-duplicates.csv", [*creators, creators[0], creators[3]])
    write_csv("creators-no-match.csv", [{**row, "market": "DE"} for row in creators])
    (ROOT / "creators-invalid.csv").write_text(
        'platform_creator_id,handle,followers\n"unterminated\n', encoding="utf-8"
    )
    ads = [row for kind, _, row in fixture if kind == "ad"]
    write_csv("ads.csv", ads)
    write_csv(
        "ads-zero.csv",
        [
            {
                **ads[0],
                **{
                    k: 0
                    for k in [
                        "impressions",
                        "clicks",
                        "spend",
                        "attributed_orders",
                        "attributed_revenue",
                    ]
                },
            }
        ],
    )
    write_csv("ads-mixed-currency.csv", [ads[0], {**ads[1], "currency": "EUR"}])
    costs = [row for kind, _, row in fixture if kind == "cost"]
    (ROOT / "costs.json").write_text(
        json.dumps(costs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    expected = {
        "data_mode": "demo",
        "creators": 50,
        "duplicates_input": 52,
        "unique_creators": 50,
        "us_spanish_auto_matches": 12,
        "ads_days": 30,
        "complete_cost_contribution_before_ads": "22.69",
        "incomplete_cost_missing": ["cogs"],
    }
    (ROOT / "expected.json").write_text(
        json.dumps(expected, indent=2), encoding="utf-8"
    )
    print("Synthetic CSV/JSON fixtures generated.")


if __name__ == "__main__":
    main()
