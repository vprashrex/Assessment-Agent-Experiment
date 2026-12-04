"""Three ways a run could go wrong without saying so, each must now fail loudly. No API calls, no network.

    uv run python tests/check_silent_failures.py
"""
import tempfile
from pathlib import Path

from refiner.agents import llm, scorer
from refiner.engine import loop
from refiner.utils import downloads

# 1. a scoring pass where every call fails is never returned as scores
real = llm.call
llm.call = lambda *a, **k: (_ for _ in ()).throw(llm.LLMError("401"))
try:
    out = {"field": "s", "type": "number", "min": 0, "max": 3}
    scorer.score_all("rubric", [{"id": "1", "input": "x"}, {"id": "2", "input": "y"}], {"m": out}, "claude-sonnet-5-5",
                     "low", 2)
    raise AssertionError("score_all returned scores from a pass where every call failed")
except llm.LLMError:
    pass
finally:
    llm.call = real

# 2. the gate refuses a baseline with no scored items
try:
    loop.decide(0, 1e9, {"exact": 5, "mae": 0.5}, 100, 100, {"closer": [], "further": []}, lambda: None)
    raise AssertionError("the gate compared a candidate against an empty baseline")
except RuntimeError:
    pass

# 3. the docs-folder matcher refuses ties and matches short whole names
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for name in ("Ana_Lopez.pdf", "Ana_Ruiz.pdf", "Bo_Chen.pdf", "Carlota_Diaz.pdf"):
        (d / name).write_bytes(b"%PDF")
    assert downloads._local(["Ana"], d) is None, "two files fit 'Ana': must refuse, not guess"
    assert downloads._local(["Ana Ruiz"], d).name == "Ana_Ruiz.pdf"
    assert downloads._local(["Bo"], d).name == "Bo_Chen.pdf", "a short whole name must still match"
    assert downloads._local(["Carlota Dias"], d).name == "Carlota_Diaz.pdf", "a near spelling must still match"
    assert downloads._local(["Zed"], d) is None

print("ok: 3 checks")
