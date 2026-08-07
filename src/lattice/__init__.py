# Lattice utilities for generating and manipulating lattice structures.
# Used by python variant of simulation driver
from .arch_lattices import gen_lattice

_CACHE = {}
_GRAPH_CACHE = {}

def adjacency_list(size: int, lattice_type: str = "square", pbc: bool = True):
    key = (size, lattice_type, pbc)
    if key not in _CACHE:
        graph = gen_lattice(lattice_type, [size, size], pbc)
        _CACHE[key] = graph.adjacency_list()
    return _CACHE[key]

def lattice_graph(size: int, lattice_type: str = "square", pbc: bool = True):
    key = (size, lattice_type, pbc)
    if key not in _GRAPH_CACHE:
        graph = gen_lattice(lattice_type, [size, size], pbc).to_networkx()
        _GRAPH_CACHE[key] = graph
    return _GRAPH_CACHE[key]
