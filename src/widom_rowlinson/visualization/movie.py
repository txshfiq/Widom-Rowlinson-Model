
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from widom_rowlinson.paths import MOVIES, require_data
from tqdm import tqdm

from matplotlib.colors import to_rgb

def darken_color(color, factor=0.9):
    """
    factor = 0.9 means 10% darker.
    Lower values produce darker colors.
    """
    rgb = to_rgb(color)
    return tuple(c * factor for c in rgb)

def plot_network_movie(G, pos, nodes_array, lat, M, z, L, skip):
    require_data()
    output_dir = MOVIES
    output_dir.mkdir(parents=True, exist_ok=True)

    colors = [
        "white", "red", "blue", "green", "yellow",
        "orange", "purple", "pink", "brown", "gray",
        "cyan", "magenta", "lime", "navy", "olive",
        "teal", "maroon", "gold", "silver", "turquoise",
        "indigo", "violet", "coral", "beige", "salmon",
        "khaki", "lavender", "plum", "chocolate", "crimson",
        "orchid", "darkgreen", "darkblue", "darkred", "darkorange",
        "darkviolet", "skyblue", "springgreen", "forestgreen", "peru",
        "slateblue", "slategray", "tan", "thistle", "tomato",
        "wheat", "steelblue", "seagreen", "aquamarine", "black"
    ]

    # Keep node order consistent with the configuration arrays.
    graph_nodes = list(G.nodes())
    xy = np.array([pos[n] for n in graph_nodes])
    node_indices = np.asarray(graph_nodes, dtype=int)

    n = G.number_of_nodes()

    fig_size = max(8, n**0.5 * 0.5)

    fig, ax = plt.subplots(figsize=(fig_size, fig_size))

    # Draw the static edges just once.
    nx.draw_networkx_edges(
        G, pos, ax=ax,
        edge_color="#888888",
        width=0.5
    )

    # Draw the nodes once, initially using the first configuration.
    scatter = ax.scatter(
        xy[:, 0], xy[:, 1],
        s=100,
        c=[colors[nodes_array[0][n]] for n in graph_nodes],
        edgecolors=[darken_color(colors[nodes_array[0][n]]) for n in graph_nodes],
        linewidths=1.5,
        zorder=2
    )

    ax.set_title(f"Lattice Type: {lat}, M: {M}, z: {z}, L: {L}", fontsize=16)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()

    # Save each frame by changing only the node colors.
    for i, nodes in enumerate(tqdm(nodes_array, desc="Generating frames")):
        
        scatter.set_color([colors[nodes[n]] for n in graph_nodes])
        scatter.set_edgecolors([darken_color(colors[nodes[n]]) for n in graph_nodes])
        if i % skip == 0:  # Save every `skip`th frame to reduce the number of files
            fig.savefig(
                output_dir / f"lattice_{lat}_{i:06d}.png",
                dpi=100,
                bbox_inches=None
            )

    plt.close(fig)
