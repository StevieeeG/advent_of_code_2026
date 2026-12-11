import os
import sys
import time
import subprocess
import statistics
import concurrent.futures
from pathlib import Path


def count_lines(file_path):
    if not file_path.exists():
        return 0, 0
    lines = file_path.read_text().splitlines()
    loc = len(lines)
    ncloc = 0
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith('#'):
            ncloc += 1
    return loc, ncloc


def check_argparse_usage(solution_path):
    try:
        content = solution_path.read_text()
        return "argparse" in content and "--input" in content
    except Exception:
        return False


def run_benchmark_iteration(cmd, day_dir, timeout=60):
    start_time = time.time()
    try:
        # Run process in the day directory so relative paths work
        result = subprocess.run(
            cmd,
            cwd=day_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        duration_ms = (time.time() - start_time) * 1000

        if result.returncode != 0:
            error = result.stderr.strip().split('\n')[-1] if result.stderr else "Unknown Error"
            return None, "Failed", error

        return duration_ms, "Success", None

    except subprocess.TimeoutExpired:
        return 60000, "Timeout", None
    except Exception as e:
        return None, "Error", str(e)


def benchmark_solution(solution_path, day_dir):
    loc, ncloc = count_lines(solution_path)

    # Detect if solution uses argparse for input
    uses_argparse = check_argparse_usage(solution_path)

    cmd = [sys.executable, solution_path.name]
    if uses_argparse:
        cmd.extend(["--input", "input.txt"])

    times = []
    status = "Success"
    error_msg = ""

    for _ in range(5):
        duration, run_status, error = run_benchmark_iteration(cmd, day_dir)

        if run_status != "Success":
            status = run_status
            error_msg = error or ""
            if run_status == "Timeout":
                times.append(duration)
            break

        times.append(duration)

    res = {
        "day": day_dir.name,
        "solution": solution_path.name,
        "status": "Success" if status == "Success" else status,
        "mean": statistics.mean(times) if times else 0,
        "median": statistics.median(times) if times else 0,
        "min": min(times) if times else 0,
        "max": max(times) if times else 0,
        "loc": loc,
        "ncloc": ncloc,
    }

    if status != "Success":
        res.update({
            "status": status,
            "error": error_msg,
            "mean": 0,
            "median": 0,
            "min": 0,
            "max": 0,
        })

    return res


def benchmark_day(day_dir):
    # Find all solution files
    solution_files = sorted(day_dir.glob("solution*.py"))

    if not solution_files:
        return []

    results = []

    for solution_path in solution_files:
        results.append(benchmark_solution(solution_path, day_dir))

    return results


def process_future_result(future, day):
    results = []
    try:
        day_results = future.result()
        if not day_results:
            print(f"[{day.name}] Skipped (no solution*.py)")
            return results

        for res in day_results:
            results.append(res)
            sol_name = res['solution']
            if res['status'] == 'Success':
                print(f"[{day.name}/{sol_name}] Success (Mean: {res['mean']:.2f}ms)")
            else:
                print(f"[{day.name}/{sol_name}] {res['status']}")
    except Exception as exc:
        print(f"[{day.name}] Generated an exception: {exc}")

    return results


def main():
    base_dir = Path(".")
    days = sorted([d for d in base_dir.iterdir() if d.is_dir() and d.name.startswith("day")])

    print(f"Benchmarking {len(days)} days (scanning for solution*.py found in each)...")
    print(f"Parallel execution using {os.cpu_count()} workers...\n")

    final_output_list = []

    with concurrent.futures.ProcessPoolExecutor() as executor:
        future_to_day = {executor.submit(benchmark_day, day): day for day in days}

        for future in concurrent.futures.as_completed(future_to_day):
            day = future_to_day[future]
            final_output_list.extend(process_future_result(future, day))

    # Sort results by day folder name and then solution name
    final_output_list.sort(key=lambda x: (x['day'], x['solution']))

    print("\n# Benchmark Results\n")
    print("| Day | Solution | Status | Mean (ms) | Median (ms) | Min (ms) | Max (ms) | LOC | NCLOC | Notes |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in final_output_list:
        note = r.get("error", "")
        print(
            f"| {r['day']} | {r['solution']} | {r['status']} | {r['mean']:.2f} | "
            f"{r['median']:.2f} | {r['min']:.2f} | {r['max']:.2f} | {r['loc']} | {r['ncloc']} | {note} |"
        )


if __name__ == "__main__":
    main()
