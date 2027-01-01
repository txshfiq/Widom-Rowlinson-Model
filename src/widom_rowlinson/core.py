from collections import deque, defaultdict
import csv
import fcntl
import math
from pathlib import Path
import time
from typing import Dict, List, Optional, Union
from widom_rowlinson.lattice.arch_lattices import gen_lattice
from widom_rowlinson.visualization.movie import plot_network_movie
from widom_rowlinson.visualization.display import plot_network
import pandas as pd
import numpy as np
from tqdm import tqdm
import gcol
import glob
from widom_rowlinson.paths import MOVIES, TRANSITIONS, require_data
import os
import networkx as nx
from numba import njit

@njit(cache=True)
def _metropolis_kernel(nodes, indices, adjacency, trials, X, z):
    for j in range(len(indices)):
        i = indices[j]
        current = nodes[i]
        trial = trials[j]

        if trial == 0:
            if current != 0 and X[j] < 1.0 / z:
                nodes[i] = 0
            continue

        if current == 0 and X[j] >= z:
            continue

        conflict = False
        for k in range(adjacency.shape[1]):
            neighbor = nodes[adjacency[j, k]]
            if neighbor != 0 and neighbor != trial:
                conflict = True
                break

        if not conflict:
            nodes[i] = trial


def binder_cumulant(data: np.ndarray) -> float:
    s_2 = data**2
    s_4 = data**4
    U_L = 1 - (1 / 3) * (np.mean(s_4) / np.mean(s_2)**2)
    return U_L


def transition_processor(
    lattice: str, M: int, z_crit: float, z_crit_err: float, transition_type: str
) -> Path:
    """Insert or replace the lattice's estimate for (M, transition_type)."""
    if not lattice.isidentifier():
        raise ValueError("lattice must be a single lattice identifier")
    if isinstance(M, bool) or not isinstance(M, (int, np.integer)) or M < 1:
        raise ValueError("M must be a positive integer")
    if not math.isfinite(z_crit) or z_crit < 0:
        raise ValueError("z_crit must be finite and nonnegative")
    if not math.isfinite(z_crit_err) or z_crit_err < 0:
        raise ValueError("z_crit_err must be finite and nonnegative")
    if transition_type not in ("G -> D", "G -> C", "C -> D"):
        raise ValueError("transition_type must be G -> D, G -> C, or C -> D")

    path = TRANSITIONS / lattice / "transitions.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = ["M", "z_crit", "z_crit_err", "transition_type"]
    with path.open("a+", newline="", encoding="utf-8") as stream:
        # Keep the lock across the entire read-modify-write operation.
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        reader = csv.reader(stream)
        header = next(reader, None)
        if header is not None and header != columns:
            raise ValueError(f"Unexpected CSV header in {path}")
        # Keep the latest measurement for any pre-existing duplicate (M, transition_type).
        rows = {(int(row[0]), row[3]): row for row in reader if row}
        rows[int(M), transition_type] = [int(M), float(z_crit), float(z_crit_err), transition_type]

        stream.seek(0)
        stream.truncate()
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows.values())
    return path



def critical_exponent(M: int, parameter: str):
    if M == 2 or parameter == "crystal":
        return {"alpha": 0, "beta": 1/8, "gamma": 7/4, "delta": 15, "eta": 1/4, "nu": 1}
    elif M == 3:
        return {"alpha": 1/3, "beta": 1/9, "gamma": 13/9, "delta": 14, "eta": 4/15, "nu": 5/6}
    elif M == 4:
        return {"alpha": 2/3, "beta": 1/12, "gamma": 7/6, "delta": 15, "eta": 1/4, "nu": 2/3}
    else:
        return None


def susceptibility(data: np.ndarray, M: int, L: int, parameter: str) -> float:
    crit = critical_exponent(M, parameter)
    if crit is None:
        return np.var(data)
    nu = crit["nu"]
    gamma = crit["gamma"]
    return np.var(data) * (L ** (gamma / nu))

def lattice_init(z: float, lattice_adjacency_list, M: int, rng: np.random.Generator) -> List[int]:
    nodes = [0] * len(lattice_adjacency_list)

    p = (M * z) / ((M * z) + 1)

    for i in range(len(nodes)):
        if rng.random() >= p:
            continue

        k = rng.integers(1, M + 1)
        conflict = False

        for index in lattice_adjacency_list[i]:
            if k != nodes[index] and nodes[index] != 0:
                conflict = True
                break

        if not conflict:
            nodes[i] = k

    return nodes

def lattice_perfect_crystal(lattice_adjacency_list, sublattice_dict, M: int, rng: np.random.Generator) -> List[int]:
    nodes = [0] * len(lattice_adjacency_list)
    for i in range(len(nodes)):
        if sublattice_dict[i] == 0:
            nodes[i] = rng.integers(1, M + 1)
        else:
            nodes[i] = 0
    return nodes

class LatticeSimulation:
    def __init__(self, z: float, L: int, M: int, lat: str = "square", p: float = 0.8, rng: Optional[np.random.Generator] = None, param: Optional[List[str]] = None):
        self.z = z
        self.z_init = z
        self.size = L
        self.M = M
        self.lattice_type = lat
        self.p = p
        self.rng = rng if rng is not None else np.random.default_rng()
        lattice = gen_lattice(lat, [L, L], True)
        self.adjacency_list = lattice.adjacency_list()
        
    
        try:
            self.sublattices_dict = gcol.node_k_coloring(
                lattice.to_networkx(), k=2, opt_alg=4, it_limit=50000
            )
        except ValueError:
            self.sublattices_dict = gcol.node_k_coloring(
                lattice.to_networkx(), k=3, opt_alg=4, it_limit=50000
            )
        self.k = max(self.sublattices_dict.values()) + 1
        # self.lattice = lattice_perfect_crystal(self.adjacency_list, self.sublattices_dict, M, self.rng)
        self.lattice = np.array(lattice_init(z, self.adjacency_list, M, self.rng))

        self.sublattices = {
            sub: np.array(
                [i for i, s in self.sublattices_dict.items() if s == sub],
                dtype=np.intp
            )
            for sub in set(self.sublattices_dict.values())
        }

        self.sub_adjacency = {
            sub: np.array(
                [self.adjacency_list[i] for i in indices],
                dtype=np.intp
            )
            for sub, indices in self.sublattices.items()
        }

        self.sublattice_indices = [
            np.array([
                site for site, sub in self.sublattices_dict.items()
                if sub == i
            ], dtype=np.intp)
            for i in range(self.k)
        ]


        if param is None:
            param = []

        if isinstance(param, (list, tuple)):
            self.param = list(param)
        else:
            self.param = [str(param)]

    def graph_details(self):
        N = len(self.adjacency_list)
        L = (np.sqrt(N))
        
        print(f"Number of nodes: {N}")
        print(f"Effective Lattice dimensions: {L} x {L}")

    def cluster_finder(self, start_node: int) -> List[int]:
        visited = [False] * len(self.lattice)
        queue = deque([start_node])
        cluster = []
        target_value = self.lattice[start_node]

        visited[start_node] = True

        while queue:
            current = queue.popleft()
            cluster.append(current)
            for neighbor in self.adjacency_list[current]:
                if not visited[neighbor] and self.lattice[neighbor] == target_value:
                    visited[neighbor] = True
                    queue.append(neighbor)

        return cluster

    def bernoulli(self, p) -> bool:
        return self.rng.random() < p

    '''
    def old_metropolis_step(self) -> None:

        nodes = self.lattice

        for sub, indices in self.sublattices.items():

            I = nodes[indices]

            I_trial = self.rng.integers(
                0, self.M + 1, size=len(indices)
            )

            X = self.rng.random(len(indices))

            neighbors = nodes[self.sub_adjacency[sub]]

            conflict = np.any(
                (I_trial[:, None] != neighbors) &
                (neighbors != 0),
                axis=1
            )

            emptying = (
                (I_trial == 0) &
                (I != 0) &
                (X < 1 / self.z)
            )

            filling = (
                (I_trial != 0) &
                (I == 0) &
                (~conflict) &
                (X < self.z)
            )

            changing = (
                (I_trial != 0) &
                (I != 0) &
                (~conflict)
            )

            update = emptying | filling | changing

            nodes[indices[update]] = I_trial[update]
    '''

    def old_metropolis_step(self) -> None:
        for sub, indices in self.sublattices.items():
            trials = self.rng.integers(0, self.M + 1, size=len(indices))
            X = self.rng.random(len(indices))

            _metropolis_kernel(
                self.lattice,
                indices,
                self.sub_adjacency[sub],
                trials,
                X,
                self.z,
            )

    def metropolis_step(self) -> None:
        nodes = self.lattice
        for _ in range(len(nodes)):
            A_remove = self.bernoulli(min(1.0, 1.0 / (self.z * self.M * self.p)))
            A_insert = self.bernoulli(min(1.0, self.z * self.M * self.p))
            p_remove = self.bernoulli(self.p)

            i = self.rng.integers(0, len(nodes))
            k = self.rng.integers(1, self.M + 1)

            if nodes[i] != 0:
                if p_remove:
                    if A_remove:
                        nodes[i] = 0
                else:
                    cluster = self.cluster_finder(i)
                    col = self.rng.integers(1, self.M + 1)
                    while col == nodes[i]:
                        col = self.rng.integers(1, self.M + 1)
                    for v in cluster:
                        nodes[v] = col
            else:
                if A_insert:
                    conflict = False
                    for index in self.adjacency_list[i]:
                        if k != nodes[index] and nodes[index] != 0:
                            conflict = True
                            break
                    if not conflict:
                        nodes[i] = k

    def demixed(self, lattice) -> float:
        arr = np.asarray(lattice, dtype=int).ravel()
        counts = np.bincount(arr, minlength=self.M + 1)[1 : self.M + 1]
        occupied = counts.sum()
        if occupied == 0:
            return 0.0
        m_i = counts / occupied
        angles = 2 * np.pi * np.arange(self.M) / self.M
        total = np.dot(m_i, np.exp(-1j * angles))
        return abs(total)

    def density(self, lattice: np.ndarray) -> float:
        return np.count_nonzero(lattice) / len(lattice)


    def crystal(self, lattice: np.ndarray) -> float:
        densities = np.array([
            np.count_nonzero(lattice[sites]) / len(sites)
            for sites in self.sublattice_indices
        ])

        return np.std(densities) * (self.k / np.sqrt(self.k - 1))

    def run(self, steps: int, equilibration: int, sim_type: str = "old", save_states: bool = False) -> Union[tuple[pd.DataFrame, float], tuple[pd.DataFrame, float, np.ndarray]]:
        if steps <= equilibration:
            columns = ["density", *self.param]
            result = (pd.DataFrame(columns=columns), 0.0)
            if save_states:
                return (*result, np.zeros((steps, len(self.lattice)), dtype=int))
            return result

        sample_count = steps - equilibration
        columns = ["density", *self.param]
        data = np.zeros((sample_count, len(columns)))
        states = np.zeros((steps, len(self.lattice)), dtype=int) if save_states else None
        loadbar = tqdm(range(steps), desc=f"Running simulation with (L={self.size}, M={self.M}, z={self.z}, p={self.p})", unit="step")
        start_time = time.perf_counter()

        for step in loadbar:
            if states is not None:
                states[step] = self.lattice

            if step >= equilibration:
                sample = np.zeros(len(columns))
                sample[0] = self.density(self.lattice)

                for idx, name in enumerate(self.param, start=1):
                    if name == "demixed":
                        sample[idx] = self.demixed(self.lattice)
                    elif name == "crystal":
                        sample[idx] = self.crystal(self.lattice)
                    else:
                        raise ValueError(f"Unsupported parameter: {name}")

                data[step - equilibration] = sample

            if isinstance(sim_type, str) and sim_type.lower() == "new":
                self.metropolis_step()
            else:
                self.old_metropolis_step()

        elapsed = time.perf_counter() - start_time
        result = (pd.DataFrame(data, columns=columns), elapsed)
        if states is not None:
            return (*result, states)
        return result

    def run_increment(self, equilibration: int, sim_type: str = "old", z_step: float = 0.1, steps: int = 1, z_max: float = 50) -> tuple[pd.DataFrame, float]:
        if z_step <= 0:
            raise ValueError("Step value must be greater than or equal to 0")

        z_1 = np.arange(self.z_init, z_max+z_step, z_step, dtype=float)
        z_2 = z_1[::-1][1:]

        z_values = np.concatenate((z_1, z_2))

        z_values = z_values[z_values > 0]
        if len(z_values) == 0:
            raise ValueError("No valid z values are available from z_init")

        density_final = {}
        density_all = []
        loadbar = tqdm(enumerate(z_values), total=len(z_values), desc=f"Running simulation with (L={self.size}, M={self.M}, z={self.z_init}, p={self.p})", unit="step")
        start_time = time.perf_counter()

        for step, z in loadbar:
            self.z = z
            for _ in range(equilibration):
                if isinstance(sim_type, str) and sim_type.lower() == "new":
                    self.metropolis_step()
                else:
                    self.old_metropolis_step()
                density_all.append(self.density(self.lattice))

            d = np.zeros(steps)
            for i in range(steps):
                if isinstance(sim_type, str) and sim_type.lower() == "new":
                    self.metropolis_step()
                else:
                    self.old_metropolis_step()
                density_all.append(self.density(self.lattice))
                d[i] = self.density(self.lattice)

            if z in density_final:
                density_final[z] = (density_final[z], d.mean())
            else:
                density_final[z] = d.mean()
    
        elapsed = time.perf_counter() - start_time
        return density_final, density_all, elapsed

    def show_movie(self, states: np.ndarray, skip: int = 10) -> None:

        require_data()
        files = glob.glob(os.path.join(MOVIES, "*"))
        for f in files:
            if os.path.isfile(f): 
                os.remove(f)

        lattice_graph = gen_lattice(self.lattice_type, [self.size, self.size], False)

        graph = lattice_graph.to_networkx()  

        plot_network_movie(graph, lattice_graph.positions, states, self.lattice_type, self.M, self.z, self.size, skip=skip)

        from pathlib import Path
        import imageio.v2 as imageio

        require_data()
        folder = MOVIES
        output = "movie.mp4"
        fps = 20

        files = sorted(folder.glob("*.png"))

        with imageio.get_writer(output, fps=fps, codec="libx264") as writer:
            for file in files:
                writer.append_data(imageio.imread(file))

        print(f"Created {output} from {len(files)} images.")
    
    def show_state(self, state: np.ndarray) -> None:
        lattice_graph = gen_lattice(self.lattice_type, [self.size, self.size], False)
        graph = lattice_graph.to_networkx()  
        plot_network(graph, lattice_graph.positions, state, self.lattice_type)


    '''
    def corr_func_new(self):
        import matplotlib.pyplot as plt
        occ = (np.array(self.lattice) != 0).astype(int)

        matrix = dist_matrix(self.adjacency_list)

        
        G = defaultdict(list)
        for i in np.flatnonzero(occ):
            for j in np.flatnonzero(occ):
                if i < j:
                    dist = matrix[i][j]
                    if (self.sublattices_dict[i] == self.sublattices_dict[j]):
                        G[dist] = 1 # FIX
            for dist, values in g.items():
                G[dist].append(np.mean(values))

        for dist, values in G.items():
            G[dist] = np.mean(values)
            

        distances = sorted(G.keys())
        correlations = [G[d] for d in distances]

        plt.figure(figsize=(8, 6))
        plt.plot(distances, correlations, marker='o')
        plt.title(f"Correlation Function (L={self.size}, M={self.M}, z={self.z})")
        plt.xlabel("Distance r")
        plt.ylabel("Average Occupancy")
        plt.grid()
        plt.show()     
    '''




            



    
    def corr_func(self, R: int):
        import matplotlib.pyplot as plt
        occ = (np.array(self.lattice) != 0).astype(int)

        corr_func = {}

        for r in range(1, R):
            corr_r = []

            for i in range(len(self.adjacency_list)):

                original = occ[i]
                visited = {i}
                queue = deque([(i, 0)])
                neighbors = []

                while queue:
                    node, dist = queue.popleft()

                    if dist == 0:
                        '''
                        if self.sublattices_dict[node] == self.sublattices_dict[i]:
                            neighbors.append(int(occ[node] == original))
                        '''
                        neighbors.append(int(occ[node] == original))
                        continue

                    for nxt in self.adjacency_list[node]:
                        if nxt not in visited:
                            visited.add(nxt)
                            queue.append((nxt, dist + 1))

                if neighbors:
                    corr_r.extend(neighbors)

            corr_func[r] = np.mean(corr_r)

        print(corr_func)

        plt.figure(figsize=(8, 6))
        plt.plot(list(corr_func.keys()), list(corr_func.values()), marker='o')
        plt.title(f"Correlation Function for Lattice (L={self.size}, M={self.M}, z={self.z}")
        plt.xlabel("Distance r")
        plt.ylabel("Correlation Function C(r)")
        plt.grid()
        plt.show()



def dist_matrix(adj):
    n = len(adj)
    # Initialize distance matrix with -1 (unreachable)
    dist = [[-1] * n for _ in range(n)]
    
    for start in range(n):
        dist[start][start] = 0
        queue = deque([start])
        
        while queue:
            curr = queue.popleft()
            for neighbor in adj[curr]:
                if dist[start][neighbor] == -1:
                    dist[start][neighbor] = dist[start][curr] + 1
                    queue.append(neighbor)
                    
    return dist

def autocorr(data: np.ndarray) -> float:
    from pymbar import timeseries
    """
    Calculate the integrated autocorrelation time of a time series.

    Args:
        data (np.ndarray): The time series data.

    Returns:
        float: The integrated autocorrelation time.
    """
    g = timeseries.statistical_inefficiency(data)
    return g
