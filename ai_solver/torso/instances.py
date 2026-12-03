"""Official SpOC-3 instances and the worked example of the official README."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .model import Graph, parse_gr

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "spoc3_torso"

# The 10-vertex graph used in the official README to explain the problem.
README_EXAMPLE_EDGES = "0 1\n0 2\n1 6\n2 8\n3 8\n3 9\n4 5\n4 6\n4 7"
# Decision vector shown in the README: torso of size 4 and width 2.
README_EXAMPLE_VECTOR = [0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6]


@dataclass(frozen=True)
class InstanceInfo:
    key: str
    label: str
    problem_id: str | None       # id for the official submission format
    source: str


INSTANCES = (
    InstanceInfo("readme", "Shembulli i README-së zyrtare (n = 10)", None,
                 "Grafi ilustrues nga README e sfidës (github.com/esa/SpOC3)."),
    InstanceInfo("easy", "easy.gr – small-graph (n = 1357, m = 2280)", "small-graph",
                 "Dataset-i zyrtar 'easy' i SpOC-3."),
    InstanceInfo("medium", "medium.gr – medium-graph (n = 1399, m = 13799)", "medium-graph",
                 "Dataset-i zyrtar 'medium' i SpOC-3."),
    InstanceInfo("hard", "hard.gr – large-graph (n = 2426, m = 253895)", "large-graph",
                 "Dataset-i zyrtar 'hard' i SpOC-3."),
)


def get_info(key: str) -> InstanceInfo:
    for i in INSTANCES:
        if i.key == key:
            return i
    raise KeyError(key)


@lru_cache(maxsize=8)
def load_instance(key: str) -> Graph:
    if key == "readme":
        return parse_gr(README_EXAMPLE_EDGES, "readme-example")
    path = DATA_DIR / f"{key}.gr"
    return parse_gr(path.read_text(), key)
