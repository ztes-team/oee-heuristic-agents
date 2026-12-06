"""llm-repair: every instance of the series is regenerated from its seed by the generator of the study."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).parent.parent / "examples" / "llm-repair"
_spec = importlib.util.spec_from_file_location("llm_repair_generator", HERE / "generator.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


def test_every_instance_of_the_series_is_regenerated():
    files = sorted((HERE / "instances" / "series-n30").glob("n30-s*.json"))
    assert len(files) == 20
    for f in files:
        I = json.loads(f.read_text())
        g = I["gen"]
        J = gen.instance(g["seed"], g["n"], g["wlo"], g["whi"], g["npairs"])
        assert all(I[k] == J[k] for k in ("D", "A", "B", "PAIRS")), f.name
