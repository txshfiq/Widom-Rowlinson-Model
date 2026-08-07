#!/usr/bin/env python3
import signac
import numpy as np
import os
from tqdm import tqdm
from scipy.optimize import curve_fit
import matplotlib.pyplot as plt
from scipy.interpolate import CubicSpline
import glob
import zipfile
from datetime import datetime
import pandas as pd
from multiprocessing import Pool


def binder_cumulant(data):
    data = np.array(data)
    s_2 = data**2
    s_4 = data**4

    U_L = 1 - (1/3)*(np.mean(s_4)/np.mean(s_2)**2)

    return U_L


def crossing_fit(L, zc, A):
    return zc + A * (1/(L))


def data_loading(job):
    try:
        L = job.sp.L
        M = job.sp.M
        z = job.sp.z
        lat = job.sp.lat
        run = job.sp.run

        filename = param + "_L" + str(L) + "_M" + str(M) + "_z" + f"{z:.3f}".replace(".", "-") + "_" + lat + "_run" + str(run) + ".npy"
        pathname = "/home/tashfiq/wr_lattice/data/sampling/" + param + "/" + filename

        data = np.load(pathname)
        data = data[burn_in:]

        U_L = binder_cumulant(data)
        return L, z, run, U_L
    except Exception as exc:
        print(f"Failed for job {job.id}: {exc}")
        raise


if __name__ == '__main__':
    # Options (Loading trajectories):
    param = 'demixed'        # type of order parameter
    N = 1500                 # number of bootstrap samples
    burn_in = 500000          # number of initial samples to discard for equilibration

    project = signac.get_project("/home/tashfiq/wr_lattice/data/workspace")
    container = {}

    jobs = list(project)

    with Pool() as pool:
        results = list(tqdm(pool.imap(data_loading, jobs), total=len(jobs), desc="Loading trajectories"))

    print(len(results), "jobs processed.")

    for item in results:
        if item is None:
            print("Warning: One of the jobs failed to load data.")
        L, z, run, U_L = item
        container.setdefault(L, {}).setdefault(z, {})[run] = U_L

    for L, z_map in container.items():
        for z, runs in z_map.items():
            run_arr = np.array(list(runs.values()))
            avgs = []
            for _ in range(N):
                sample = np.random.choice(run_arr, size=len(run_arr), replace=True)
                ensemble_avg = np.mean(sample)
                avgs.append(ensemble_avg)
            
            runs['avgs'] = avgs

    sorted_container = {k: dict(sorted(v.items())) for k, v in sorted(container.items())}
    print("Were all the jobs processed?:", all(len(runs) == len(jobs) // len(sorted_container) for z_map in sorted_container.values() for runs in z_map.values()))

    for key, value in sorted_container.items():
        print(f"Lattice size {key}: {len(value)} z values")
        for z_key, z_value in value.items():
            print(f"  z={z_key}: {len(z_value)} runs, {len(z_value['avgs'])} bootstrap samples")

    graphs_dir = os.path.join(os.getcwd(), "bootstrap_graphs")
    os.makedirs(graphs_dir, exist_ok=True)

    critical_points = []
    int_pts = np.array([])
    L_finite = np.array(list(sorted_container.keys())[:-1])

    more_than_one_root = False
    no_root_found = False

    # Options (Processing data):
    cubic_spline = False     # whether to use cubic spline interpolation for root finding
    fixed_window = True      # whether to use a fixed window for root finding
    generate_graphs = False  # whether to generate graphs for each bootstrap sample
    reset_bootstrap = False  # cancel a bootstrap sample if no intersection is found
    fix_window_fitting = None  # fixed window for fitting the crossing points
    n = 3                   # degree of polynomial for fitting the crossing points
    guess = 2.06


    files = glob.glob(os.path.join('/home/tashfiq/wr_lattice/src/actions/bootstrap_graphs', '*'))
    for f in files:
        if os.path.isfile(f):
            os.remove(f)

    batches = tqdm(range(N))

    for i in batches:
        batches.set_description(f'Processing bootstrap samples')
        int_pts_i = np.array([])
        prev_L = None
        skip_next = False

        for L, z_map in sorted_container.items():

            if fixed_window:
                min_z = min(z_map.keys())
                max_z = max(z_map.keys())
            else:
                min_z = -100000
                max_z = 100000

            if prev_L is None:
                prev_L = L
                continue

            prev_line = []
            line = []
            for z, runs in z_map.items():
                prev_cumulant = sorted_container[prev_L][z]['avgs'][i]
                cumulant = runs['avgs'][i]
                prev_line.append(prev_cumulant)
                line.append(cumulant)

            y_diff = np.array(prev_line) - np.array(line)
            x_data = np.array(list(z_map.keys()))

            if fix_window_fitting:
                x_data = np.array(list(z_map.keys()))
                mask = (x_data >= fix_window_fitting[0]) & (x_data <= fix_window_fitting[1])
                x_data = x_data[mask]
                y_diff = y_diff[mask]

            if cubic_spline:
                cs = CubicSpline(x_data, y_diff, bc_type='natural')
                roots = cs.roots()
                all_roots = roots[np.isreal(roots)].real
                all_roots = all_roots[(all_roots >= min_z) & (all_roots <= max_z)]
            else:
                coeffs = np.polyfit(x_data, y_diff, n)
                roots = np.roots(coeffs)
                all_roots = roots[np.isreal(roots)].real
                all_roots = all_roots[(all_roots >= min_z) & (all_roots <= max_z)]


            if len(all_roots) == 0:
                no_root_found = True
                if reset_bootstrap:
                    skip_next = True
                    break
                else:
                    all_roots = guess
                    int_pts_i = np.append(int_pts_i, guess)
            elif len(all_roots) > 1:
                more_than_one_root = True
                correct = np.argmin(np.abs(all_roots - guess))
                all_roots = all_roots[correct].item()
                int_pts_i = np.append(int_pts_i, all_roots)
            else:
                int_pts_i = np.append(int_pts_i, all_roots.item())

            prev_L = L
        if skip_next:
            continue
        int_pts = np.vstack([int_pts, int_pts_i]) if int_pts.size else int_pts_i

        if generate_graphs:
            plt.figure()
            for L, z_map in sorted_container.items():
                zs = np.array(sorted(z_map.keys()))
                u_values = np.array([z_map[z]['avgs'][i] for z in zs])
                plt.plot(zs, u_values, marker='o', linestyle='None', label=f'L={L}')

                zs_smooth = np.linspace(zs.min(), zs.max(), 200)
                if cubic_spline:
                    cs = CubicSpline(zs, u_values, bc_type='natural')
                    fit_values = cs(zs_smooth)
                    plt.plot(zs_smooth, fit_values, linestyle='-', label=f'L={L} spline fit')
                else:
                    coeffs = np.polyfit(zs, u_values, n)
                    fit_values = np.polyval(coeffs, zs_smooth)
                    plt.plot(zs_smooth, fit_values, linestyle='-', label=f'L={L} cubic fit')

            plt.xlabel('Activity $z$')
            plt.ylabel(r'Cumulant $U_L$')
            plt.title(f'Bootstrap sample {i+1}: $U_L$ vs activity')
            plt.legend(fontsize='small', loc='best')
            plt.tight_layout()
            sample_path = os.path.join(graphs_dir, f'bootstrap_sample_{i+1:04d}.png')
            plt.savefig(sample_path, dpi=300, bbox_inches='tight')
            plt.close()

        popt, pcov = curve_fit(crossing_fit, L_finite, int_pts_i)
        critical_points = np.append(critical_points, popt[0])

    print('Bootstrap processing done!')

    # Transition point analysis:
    critical_points = np.array(critical_points)
    print(f'Critical point: {np.mean(critical_points)} ± {np.std(critical_points)}')

    points = np.mean(int_pts, axis=0)
    errors = np.std(int_pts, axis=0)

    plt.errorbar(1/L_finite, points, yerr=errors, fmt='o', label='Data')

    x_smooth = np.linspace(1e-6, max(1/L_finite), 200)
    L_smooth = 1 / x_smooth
    plt.plot(x_smooth, crossing_fit(L_smooth, *popt), 'r-', label='Fitted Curve')

    plt.ylim()

    plt.xlabel(r'$L^{-1}$')
    plt.ylabel(r'Crossing Point $z_c(L)$')
    plt.legend()
    plt.savefig('finite-size_scaling.png', dpi=300, bbox_inches='tight')

    plt.figure()
    plt.hist(critical_points, bins=40, color='skyblue', edgecolor='black')
    plt.title('Distribution of Critical Points from Bootstrap Samples')
    plt.xlabel('Critical Point $z_c$')
    plt.ylabel('Frequency')
    plt.savefig('zc_distribution.png', dpi=300, bbox_inches='tight')

    for i in range(int_pts.shape[1]):
        plt.figure()
        plt.hist(int_pts[:, i], bins=40, color='skyblue', edgecolor='black')
        plt.title('Distribution of Intersection Points for L={}'.format(L_finite[i]))
        plt.xlabel('Intersection Point $z_c(L)$')
        plt.ylabel('Frequency')
        plt.savefig('intersection_distribution_L_{}.png'.format(L_finite[i]), dpi=300, bbox_inches='tight')

    print()
    if more_than_one_root:
        print('Warning: More than one intersection was found for some bootstrap samples.')
    if no_root_found:
        print('Warning: No intersection was found for some bootstrap samples.')
    print()
    if reset_bootstrap:
        print('Bootstrap samples with no intersection were skipped due to reset_bootstrap=True. Total valid bootstrap samples: {}'.format(int_pts.shape[0]))
        print('Number of discarded samples: {}'.format(N - int_pts.shape[0]))

    output_dir = '/home/tashfiq/wr_lattice/data/transitions'
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    zip_filename = f'bootstrap_analysis_{timestamp}.zip'
    zip_filepath = os.path.join(output_dir, zip_filename)

    plot_files = [
        'finite-size_scaling.png',
        'zc_distribution.png'
    ]

    for i in range(int_pts.shape[1]):
        plot_files.append(f'intersection_distribution_L_{L_finite[i]}.png')

    summary_content = f"""Bootstrap Analysis Summary
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Parameters:
- Number of bootstrap samples: {N}
- Lattice sizes analyzed: {list(L_finite)}
- Order Parameter: {param}
- Model Properties:
    - Number of Species (M): {jobs[0].sp.M}
    - Lattice Sizes (L): {list(sorted_container.keys())}
    - Fugacity (z): {list(sorted_container[next(iter(sorted_container))].keys())}
    - Lattice Type: {jobs[0].sp.lat}


Results:
- Critical point: {np.mean(critical_points):.6f} ± {np.std(critical_points):.6f}

Warnings:
- More than one root found: {more_than_one_root}
- No root found (for some samples): {no_root_found}

Fitting function parameters (   z(L) = zc + A * (1/L)   ):
- zc (extrapolated critical point): {popt[0]:.6f}
- A (finite-size scaling amplitude): {popt[1]:.6f}
"""

    with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for plot_file in plot_files:
            if os.path.exists(plot_file):
                zipf.write(plot_file, arcname=plot_file)
                print(f'Added to zip: {plot_file}')
            else:
                print(f'Warning: {plot_file} not found')

        zipf.writestr('summary.txt', summary_content)
        print('Added to zip: summary.txt')

    print(f'\n✓ Zip file created: {zip_filename}')
    print(f'  Location: {zip_filepath}')
