"""python -m refiner.evaluate --sheet S.xlsx --prompt rubric.md --run runs/name [--context C.md] [options]

Evaluator only, no refinement: the rubric scores every row of the sheet and writes its analysis and verdict, then
<run>/evaluation.xlsx holds the sheet with Claude's columns appended and a side-by-side comparison with the human
scores and comments. The model never sees the human values. Rerunning the same command resumes."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import agents, prompts
from .agents import llm, spend
from .agents.layers import files_of, reference
from .agents.scorer import output_schema, parse_output
from .config import DEFAULTS, EFFORTS, HELP, RunConfig
from .engine import events
from .engine.loop import NeedsAnswers, Run, setup_run
from .engine.run import finish
from .utils import excel
from .utils.excel import read_sheet

FLAGS = ("sheet", "prompt", "run", "context", "sheet_name", "docs_dir", "model", "effort", "n", "workers")


def schema_of(outs: dict[str, dict]) -> dict:
    props = {}
    for o in outs.values():
        props[o["field"]] = output_schema(o)["properties"][o["field"]]
        props[f"{o['field']}_analysis"] = {"type": "string"}
    props["verdict"] = {"type": "string"}
    return {"type": "object", "properties": props, "required": list(props)}


def evaluate(cfg: RunConfig, run: Run, setup: dict, items: list[dict]) -> dict[str, dict]:
    """item id -> the model's whole answer; answers already in <run>/evaluation/answers.json are kept."""
    outs = {m["key"]: m["output"] for m in agents.metrics_of(setup)}
    schema, rubric = schema_of(outs), Path(cfg.prompt).read_text()
    done: dict = run.read("evaluation/answers.json", {})

    def one(it: dict) -> tuple[str, dict]:
        try:
            a = llm.call(cfg.scorer, rubric, prompts.render("evaluator", submission=it["input"]), schema,
                         effort=cfg.scorer_effort, files=files_of(it), role="scorer")
        except llm.LLMError as e:
            a = {"error": str(e)}
        return it["id"], a

    try:
        with ThreadPoolExecutor(cfg.workers) as ex:
            for i, a in ex.map(one, [it for it in items if it["id"] not in done or "error" in done[it["id"]]]):
                done[i] = a
                print(f"{len(done)}/{len(items)} {i}" + (f" FAILED {a['error']}" if "error" in a else ""), flush=True)
    finally:  # ex.map yields in order, so a crash keeps everything finished before it
        run.write("evaluation/answers.json", done)
    return done


def human(v, out) -> tuple:
    """(human score, human note) from a reference; feedback-mode references are verdicts on an earlier AI run."""
    v = reference(v, out)
    return (v["old"], f"reviewer: {v['verdict']}") if isinstance(v, dict) else (v, "")


def workbook(run: Run, cfg: RunConfig, setup: dict, items: list[dict], answers: dict) -> Path:
    ms = agents.metrics_of(setup)
    results, compare = [], []
    for row, it in zip(excel.results_rows(items, {}, setup, read_sheet(Path(cfg.sheet), cfg.sheet_name)), items):
        a = answers.get(it["id"], {})
        for m in ms:
            f, o = m["output"]["field"], m["output"]
            claude = parse_output(a, o)
            row[f"Claude {f}"], row[f"Claude {f} analysis"] = claude, a.get(f"{f}_analysis", a.get("error", ""))
            h, note = human(it["truths"].get(m["key"]), o)
            if h is not None and claude is not None:
                row[f"Claude {f} vs human"] = round(claude - h, 2) if o["type"] == "number" else ("same" if claude == h else "differs")
            compare.append({"id": it["id"], "metric": m["key"], "human": h, "claude": claude,
                            "difference": row.get(f"Claude {f} vs human", ""),
                            "human comment": it["rationales"].get(m["key"]) or note,
                            "claude analysis": a.get(f"{f}_analysis", ""), "claude verdict": a.get("verdict", "")})
        row["Claude verdict"] = a.get("verdict", "")
        results.append(row)
    path = run.dir / "evaluation.xlsx"
    excel.write(path, {"Evaluation": results, "Comparison": compare})
    return path


def main() -> None:
    p = argparse.ArgumentParser(prog="evaluate", description=__doc__.split("\n\n")[1])
    for name in FLAGS:
        kw = {"help": HELP[name]}
        kw.update({"required": True} if name in ("sheet", "prompt", "run") else {"default": DEFAULTS[name]})
        kw["type"] = int if name in ("n", "workers") else str
        if name == "effort":
            kw["choices"] = EFFORTS
        p.add_argument(f"--{name.replace('_', '-')}", **kw)
    a = vars(p.parse_args())
    cfg = RunConfig(**a, split="100/0", scorer_effort=a["effort"])  # one effort for parser and evaluator
    run = Run(Path(cfg.run))
    spend.attach(run.dir)
    spend.start(spend.read(run.dir))
    try:
        setup, items = setup_run(run, cfg)  # parser: which columns are inputs, ids, human scores and comments
    except NeedsAnswers as e:
        events.emit(run.dir, "setup.questions", questions=e.questions)
        sys.exit(str(e))
    answers = evaluate(cfg, run, setup, items)
    print(f"wrote {workbook(run, cfg, setup, items, answers)}")
    finish(run)


if __name__ == "__main__":
    main()
