"""Run every model call the benchmark and the dashboard replay, and cache the outputs.

    python -m ippes.precompute

Needs network access to Hugging Face. The DeepSeek steps run when DEEPSEEK_API_KEY is set.
"""
import sys

from ippes.case import load_case
from ippes.evaluate import markdown, run_benchmark
from ippes.ontology import Ontology


def main() -> int:
    results, _ = run_benchmark(load_case(), Ontology.load(), live=True)
    print(markdown(results))
    if results["unavailable"]:
        print("Model outputs still missing for:", ", ".join(results["unavailable"]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
