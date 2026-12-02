"""python -m refiner.assess --sheet S.xlsx --prompt rubric.md --columns "A,B,C" [--run DIR] [--batch 20] [--budget USD] [options]

Reusable and programme-agnostic: each row of the sheet goes to the model with the rubric as system prompt, the model
writes one finding per requested column, and a copy of the sheet is saved with those columns appended (a column that
already exists is overwritten). Original file untouched. Rows run in batches (threads); after each batch the workbook,
<run>/answers.json and <run>/spend.json are saved and the cumulative cost printed. Rerun to resume.
Text cells only: links and attachments are not fetched."""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import prompts
from .agents import llm, spend
from .config import DEFAULTS, EFFORTS, HELP
from .utils.excel import read_sheet


def main() -> None:
    p = argparse.ArgumentParser(prog="assess", description=__doc__.split("\n\n")[0])
    p.add_argument("--sheet", required=True, help=HELP["sheet"])
    p.add_argument("--prompt", required=True, help="the rubric: the model's system prompt")
    p.add_argument("--columns", required=True, help="comma-separated names of the columns to add, one finding each")
    p.add_argument("--run", help="folder for every output file (workbook, answers cache, spend ledger); "
                                 "default: next to the sheet")
    p.add_argument("--batch", type=int, default=20, help="rows per batch; progress, cost and the workbook are saved after each")
    p.add_argument("--budget", type=float, help="USD for the whole run (this folder, resumes included): no batch starts "
                                                "past it and no model call starts above it")
    p.add_argument("--sheet-name", help=HELP["sheet_name"])
    p.add_argument("--model", default=DEFAULTS["model"], help=HELP["model"])
    p.add_argument("--effort", default="medium", choices=EFFORTS, help=HELP["effort"])
    p.add_argument("--n", type=int, help="only the first N rows")
    p.add_argument("--workers", type=int, default=DEFAULTS["workers"], help=HELP["workers"])
    a = p.parse_args()

    cols = [c.strip() for c in a.columns.split(",") if c.strip()]
    sheet = Path(a.sheet)
    folder = Path(a.run) if a.run else sheet.parent
    folder.mkdir(parents=True, exist_ok=True)
    out, cache = folder / f"{sheet.stem}_assessed.xlsx", folder / "answers.json"
    rubric = Path(a.prompt).read_text()
    df = read_sheet(sheet, a.sheet_name)
    df = df.head(a.n) if a.n else df
    schema = {"type": "object", "properties": {c: {"type": "string"} for c in cols}, "required": cols}
    done: dict = json.loads(cache.read_text()) if cache.exists() else {}
    spend.attach(folder)  # <run>/spend.json: the cost survives a resume
    spend.start(spend.read(folder))
    llm.HARD_CAP["usd"] = a.budget

    def one(i: int) -> tuple[str, dict]:
        row = "\n".join(f"{c}: {v}" for c, v in df.loc[i].items() if pd.notna(v) and c not in cols and str(v).strip())
        try:
            return str(i), llm.call(a.model, rubric, prompts.render("assessor", row=row), schema, effort=a.effort, role="scorer")
        except (llm.LLMError, spend.BudgetExceeded) as e:
            return str(i), {"error": str(e)}

    def save() -> None:
        cache.write_text(json.dumps(done, ensure_ascii=False, indent=1))
        for c in cols:
            df[c] = [done.get(str(i), {}).get(c, done.get(str(i), {}).get("error", "")) for i in df.index]
        df.to_excel(out, index=False)

    todo = [i for i in df.index if str(i) not in done or "error" in done[str(i)]]
    with ThreadPoolExecutor(a.workers) as ex:
        for start in range(0, len(todo), a.batch):
            if a.budget and spend.total() >= a.budget:
                print(f"STOPPED: budget ${a.budget:.2f} reached; rerun with a higher --budget to continue", flush=True)
                break
            for k, ans in ex.map(one, todo[start:start + a.batch]):
                done[k] = ans
            save()  # ponytail: a crash loses at most the batch in flight
            failed = sum("error" in done[str(i)] for i in todo[start:start + a.batch])
            ok = sum("error" not in v for v in done.values())
            print(f"batch {start // a.batch + 1}: rows {ok}/{len(df)} done, {failed} failed · cumulative cost ${spend.total():.2f}"
                  + (f" of ${a.budget:.2f}" if a.budget else ""), flush=True)
    save()
    print(f"wrote {out} · spent ${spend.total():.2f}")


if __name__ == "__main__":
    main()
