"""Run or update the project. This file uses the `doit` Python package. It works
like a Makefile, but is Python-based

"""

#######################################
## Configuration and Helpers for PyDoit
#######################################
## Make sure the src folder is in the path
import sys

sys.path.insert(1, "./src/")

import shutil
from os import environ
from pathlib import Path

from doit.tools import config_changed

from settings import (
    DATABENTO_DATASET,
    DJX_SECID,
    END_DATE,
    FOMC_WINDOW_MINUTES,
    REPLICATION_END,
    SPX_SECID,
    START_DATE,
    TENORS_M,
    config,
)

## `doit` with no arguments runs only default_tasks. Every P18 task is declared
## below (see `doit list`), but a task joins this list only in the PR that
## implements its module, so `doit` stays green while modules are stubs.
## Run any task by name: `doit pull_gsw`.
DOIT_CONFIG = {
    "backend": "sqlite3",
    "dep_file": "./.doit-db.sqlite",
    "default_tasks": [
        "config",
        "pull_databento",
        "calc_fomc_surprises",
        "calc_treasury_arbitrage",
        "pull_optionmetrics",
        "pull_crsp_treasury",
        "clean_options",
        "calc_box_rates",
        "calc_bidask",
        "calc_box_executable",
        "calc_tables:table_4",
        "calc_tables:table_7",
        "calc_tables:extension",
        "calc_tables:filter_funnel",
        "calc_tables:box_r2_coverage",
        "calc_tables:box_quote_rule",
        "pull_gsw",
        "pull_fred",
        "pull_zerocd",
        "calc_benchmarks",
        "calc_tables:box_vs_zerocd",
        ## Tables 1 and 2 have replication tests that fail by design (OIS and GC
        ## repo are n/a without Bloomberg; LIBOR is the zerocd curve). run_pytest
        ## reports replication results without failing doit, so they build here.
        "calc_tables:table_1",
        "calc_tables:table_2",
        "calc_tables:table_3",
        "calc_tables:gsw_vs_cmt",
        "calc_tables:table_11",
        "run_notebooks",
        "compile_latex_docs",
        "build_chartbook_site",
        "run_pytest",
    ],
}


BASE_DIR = config("BASE_DIR")
DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
OS_TYPE = config("OS_TYPE")

## Helpers for handling Jupyter Notebook tasks
environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

# fmt: off
## Helper functions for automatic execution of Jupyter notebooks
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"
def jupyter_to_md(notebook_path, output_dir=OUTPUT_DIR):
    """Requires jupytext"""
    return f"jupytext --to markdown --output-dir={output_dir} {notebook_path}"
def jupyter_clear_output(notebook_path):
    """Clear the output of a notebook"""
    return f"jupyter nbconvert --ClearOutputPreprocessor.enabled=True --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
# fmt: on


def mv(from_path, to_path):
    """Move a file to a folder"""
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {from_path} {to_path}"
    else:
        command = f"move {from_path} {to_path}"
    return command


def copy_file(origin_path, destination_path, mkdir=True):
    """Create a Python action for copying a file."""

    def _copy_file():
        origin = Path(origin_path)
        dest = Path(destination_path)
        if mkdir:
            dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)

    return _copy_file


##################################
## Begin rest of PyDoit tasks here
##################################


def task_config():
    """Create empty directories for data and output if they don't exist"""
    return {
        "actions": ["python ./src/settings.py"],
        "targets": [DATA_DIR, OUTPUT_DIR],
        "file_dep": ["./src/settings.py"],
        "clean": [],
    }


##################################
## P18 pipeline: pull -> clean -> calc -> tables
##################################
## Each task declares its file_dep and targets, so doit reruns exactly what
## changed. Pulls depend on the parameters they use through config_changed, not
## on settings.py itself: editing a comment in settings.py must not re-pull years
## of OptionMetrics (and send Duo pushes). Raw pulls set "clean": [] so that
## `doit clean` never deletes them.

INDEXES = {"SPX": SPX_SECID, "DJX": DJX_SECID}
YEARS = range(int(START_DATE[:4]), int(END_DATE[:4]) + 1)
SAMPLE = {"START_DATE": START_DATE, "END_DATE": END_DATE}

OPPRCD = [DATA_DIR / f"opprcd_{i}_{y}.parquet" for i in INDEXES for y in YEARS]
ZEROCD = DATA_DIR / "optionm_zerocd.parquet"
GSW = DATA_DIR / "gsw_yield_curve.parquet"
FRED = DATA_DIR / "fred.parquet"
FUTURES_DAILY = DATA_DIR / "futures_daily.parquet"
ZQ_EVENT_TRADES = DATA_DIR / "zq_event_trades.parquet"
CRSP_TREASURY = [DATA_DIR / "crsp_tfz_dly.parquet", DATA_DIR / "crsp_tfz_iss.parquet"]
FOMC_CALENDAR = MANUAL_DATA_DIR / "fomc_announcements.csv"

CLEAN_OPTION_PAIRS = DATA_DIR / "clean_option_pairs.parquet"
FILTER_FUNNEL = DATA_DIR / "option_filter_funnel.parquet"
BOX_RATES_BY_EXPIRY = DATA_DIR / "box_rates_by_expiry.parquet"
BOX_RATES_FIXED_TENOR = DATA_DIR / "box_rates_fixed_tenor.parquet"
BOX_RATES_FIXED_TENOR_QUOTE_RULE = DATA_DIR / "box_rates_fixed_tenor_quote_rule.parquet"
BIDASK_DAILY = DATA_DIR / "bidask_daily.parquet"
BOX_EXECUTABLE = DATA_DIR / "box_executable_by_expiry.parquet"
BENCHMARK_RATES = DATA_DIR / "benchmark_rates.parquet"
FOMC_SURPRISES = DATA_DIR / "fomc_surprises.parquet"
TREASURY_SPREADS = DATA_DIR / "treasury_spreads.parquet"

TABLES_DIR = OUTPUT_DIR / "tables"
FUNNEL_TABLE = TABLES_DIR / "filter_funnel.tex"
## The replication tests read these, so run_pytest reruns when they change.
REPLICATION_TABLES = [TABLES_DIR / f"table_{n}.parquet" for n in (1, 2, 3, 4, 7, 11)]


def task_pull_optionmetrics():
    """Pull SPX and DJX option quotes from OptionMetrics (WRDS), year by year"""
    return {
        "actions": ["python ./src/pull_optionmetrics.py"],
        "file_dep": ["./src/pull_optionmetrics.py"],
        "targets": OPPRCD,
        "uptodate": [config_changed({**SAMPLE, "INDEXES": INDEXES})],
        "clean": [],
        "verbosity": 2,  # the pull is long: show its progress as it runs
    }


def task_pull_zerocd():
    """Pull the OptionMetrics zero-coupon curve (WRDS)"""
    return {
        "actions": ["python ./src/pull_zerocd.py"],
        "file_dep": ["./src/pull_zerocd.py"],
        "targets": [ZEROCD],
        "uptodate": [config_changed(SAMPLE)],
        "clean": [],
    }


def task_pull_gsw():
    """Download the GSW Treasury yield curve from the Fed"""
    return {
        "actions": ["python ./src/pull_gsw.py"],
        "file_dep": ["./src/pull_gsw.py"],
        "targets": [GSW],
        "uptodate": [config_changed(SAMPLE)],
        "clean": [],
    }


def task_pull_fred():
    """Pull benchmark rate series from FRED"""
    return {
        "actions": ["python ./src/pull_fred.py"],
        "file_dep": ["./src/pull_fred.py"],
        "targets": [FRED],
        "uptodate": [config_changed(SAMPLE)],
        "clean": [],
    }


def task_pull_databento():
    """Pull CME futures daily bars, and ZQ trades around FOMC announcements"""
    return {
        "actions": ["python ./src/pull_databento.py"],
        "file_dep": ["./src/pull_databento.py", FOMC_CALENDAR],
        "targets": [FUTURES_DAILY, ZQ_EVENT_TRADES],
        "uptodate": [
            config_changed(
                {
                    **SAMPLE,
                    "DATABENTO_DATASET": DATABENTO_DATASET,
                    "FOMC_WINDOW_MINUTES": FOMC_WINDOW_MINUTES,
                }
            )
        ],
        "clean": [],
    }


def task_pull_crsp_treasury():
    """Pull CRSP Treasury daily quotes and issue information (WRDS)"""
    return {
        "actions": ["python ./src/pull_crsp_treasury.py"],
        "file_dep": ["./src/pull_crsp_treasury.py"],
        "targets": CRSP_TREASURY,
        "uptodate": [config_changed(SAMPLE)],
        "clean": [],
    }


def task_clean_options():
    """Filter the raw option quotes into matched call-put pairs"""
    return {
        "actions": ["python ./src/clean_options.py"],
        # pull_optionmetrics.py too: clean_options reads the raw files' metadata with it.
        "file_dep": ["./src/clean_options.py", "./src/pull_optionmetrics.py", *OPPRCD],
        "targets": [CLEAN_OPTION_PAIRS, FILTER_FUNNEL],
        "clean": True,
    }


def task_calc_box_rates():
    """Estimate box rates by expiry, and interpolate them to fixed tenors"""
    return {
        "actions": ["python ./src/calc_box_rates.py"],
        # clean_options.py too: the quote rule re-applies its MIN_STRIKES.
        "file_dep": ["./src/calc_box_rates.py", "./src/clean_options.py", CLEAN_OPTION_PAIRS],
        "targets": [
            BOX_RATES_BY_EXPIRY,
            BOX_RATES_FIXED_TENOR,
            BOX_RATES_FIXED_TENOR_QUOTE_RULE,
        ],
        "uptodate": [config_changed({"TENORS_M": TENORS_M})],
        "clean": True,
    }


def task_calc_bidask():
    """Daily median relative bid-ask spreads, by index and option type"""
    return {
        "actions": ["python ./src/calc_bidask.py"],
        "file_dep": ["./src/calc_bidask.py", CLEAN_OPTION_PAIRS],
        "targets": [BIDASK_DAILY],
        "clean": True,
    }

def task_calc_box_executable():
    """Executable box rates (lend at the asks, borrow at the bids), by expiry"""
    return {
        "actions": ["python ./src/calc_box_executable.py"],
        "file_dep": ["./src/calc_box_executable.py", CLEAN_OPTION_PAIRS],
        "targets": [BOX_EXECUTABLE],
        "clean": True,
    }


def task_calc_benchmarks():
    """Benchmark rates on the box-rate tenors, in common units"""
    return {
        "actions": ["python ./src/calc_benchmarks.py"],
        ## FUTURES_DAILY gives zq_implied, Table 1's OIS stand-in.
        "file_dep": ["./src/calc_benchmarks.py", GSW, FRED, ZEROCD, FUTURES_DAILY],
        "targets": [BENCHMARK_RATES],
        "uptodate": [config_changed({"TENORS_M": TENORS_M})],
        "clean": True,
    }


def task_calc_fomc_surprises():
    """Fed funds futures surprises for each FOMC announcement"""
    return {
        "actions": ["python ./src/calc_fomc_surprises.py"],
        "file_dep": [
            "./src/calc_fomc_surprises.py",
            "./src/pull_databento.py",
            FOMC_CALENDAR,
            ZQ_EVENT_TRADES,
            FUTURES_DAILY,
        ],
        "targets": [FOMC_SURPRISES, DATA_DIR / "fomc_surprises_overlap.parquet"],
        "clean": True,
    }


def task_calc_treasury_arbitrage():
    """Treasury market spreads for Table 11 (CRSP and GSW)"""
    return {
        "actions": ["python ./src/calc_treasury_arbitrage.py"],
        "file_dep": [
            "./src/calc_treasury_arbitrage.py",
            "./src/pull_crsp_treasury.py",
            *CRSP_TREASURY,
            GSW,
        ],
        "targets": [TREASURY_SPREADS],
        "clean": True,
    }


## One calc_tables subtask per table, each depending only on its own inputs, so a
## table builds as soon as its inputs exist (`doit calc_tables:table_4`). To add a
## table: a builder in calc_tables.BUILDERS, a line here, and, once its inputs are
## on main, its subtask in default_tasks. Table 9 is still to come.
TABLE_TASKS = {
    # name: (inputs, targets)
    "table_1": (
        [BOX_RATES_FIXED_TENOR, BENCHMARK_RATES],
        [TABLES_DIR / "table_1.parquet", TABLES_DIR / "table_1.tex"],
    ),
    ## Table 2's OIS and GC repo rows are n/a without Bloomberg (see run_pytest).
    "table_2": (
        [BOX_RATES_FIXED_TENOR, BENCHMARK_RATES],
        [TABLES_DIR / "table_2.parquet", TABLES_DIR / "table_2.tex"],
    ),
    "table_3": (
        [BOX_RATES_FIXED_TENOR, BENCHMARK_RATES],
        [TABLES_DIR / "table_3.parquet", TABLES_DIR / "table_3.tex"],
    ),
    "table_4": (
        [BOX_RATES_FIXED_TENOR],
        [TABLES_DIR / "table_4.parquet", TABLES_DIR / "table_4.tex"],
    ),
    "table_11": (
        [DATA_DIR / "treasury_spreads.parquet"],
        [TABLES_DIR / "table_11.parquet", TABLES_DIR / "table_11.tex"],
    ),
    "table_7": (
        [BOX_RATES_FIXED_TENOR, BIDASK_DAILY],
        [TABLES_DIR / "table_7.parquet", TABLES_DIR / "table_7.tex"],
    ),
    "extension": (
        [BOX_EXECUTABLE, BENCHMARK_RATES],
        [
            TABLES_DIR / "extension.tex",
            TABLES_DIR / "extension_vs_treasury.tex",
            OUTPUT_DIR / "extension_band_12m.html",
        ],
    ),
    "filter_funnel": ([FILTER_FUNNEL], [FUNNEL_TABLE]),
    "box_r2_coverage": (
        [BOX_RATES_BY_EXPIRY, BOX_RATES_FIXED_TENOR],
        [TABLES_DIR / "box_r2_coverage.tex"],
    ),
    "box_quote_rule": (
        [BOX_RATES_FIXED_TENOR, BOX_RATES_FIXED_TENOR_QUOTE_RULE],
        [TABLES_DIR / "box_quote_rule.tex"],
    ),
    "box_vs_zerocd": (
        [BOX_RATES_FIXED_TENOR, BENCHMARK_RATES],
        [TABLES_DIR / "box_vs_zerocd.tex"],
    ),
    "gsw_vs_cmt": ([BENCHMARK_RATES], [TABLES_DIR / "gsw_vs_cmt.tex"]),
}

## The report's tables: the .tex of every calc_tables subtask in default_tasks.
## compile_latex_docs depends on them, so doit builds them first and rebuilds the
## PDF when one changes. A table outside default_tasks (table_1, table_2) isn't
## listed: nothing in a fresh clone's doit builds it, so the report shows its
## placeholder instead of failing on a missing file.
REPORT_TABLES = [
    target
    for name, (_, targets) in TABLE_TASKS.items()
    if f"calc_tables:{name}" in DOIT_CONFIG["default_tasks"]
    for target in targets
    if Path(target).suffix == ".tex"
]


def task_calc_tables():
    """Write the report's tables: LaTeX, plus parquet for the replication tests"""
    for name, (inputs, targets) in TABLE_TASKS.items():
        yield {
            "name": name,
            "actions": [f"python ./src/calc_tables.py {name}"],
            # paper_values.py too: the paper's numbers are printed beside ours.
            "file_dep": ["./src/calc_tables.py", "./src/paper_values.py", *inputs],
            "targets": targets,
            "uptodate": [
                config_changed(
                    {"SAMPLE": SAMPLE, "REPLICATION_END": REPLICATION_END}
                )
            ],
            "clean": True,
        }


## Notebooks to run, keyed by file name, each with "path", "file_dep" and
## "targets".
notebook_tasks = {
    "01_pipeline_tour.ipynb.py": {
        "path": "./src/01_pipeline_tour.ipynb.py",
        "file_dep": [
            "./src/calc_box_rates.py",
            "./src/calc_tables.py",
            FILTER_FUNNEL,
            CLEAN_OPTION_PAIRS,
            BOX_RATES_BY_EXPIRY,
            BOX_RATES_FIXED_TENOR,
            BENCHMARK_RATES,
            BIDASK_DAILY,
            BOX_EXECUTABLE,
        ],
        "targets": [],
    },
}


# fmt: off
def task_run_notebooks():
    """Preps the notebooks for presentation format.
    Execute notebooks if the script version of it has been changed.
    """
    for notebook in notebook_tasks.keys():
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix("")  # strips .py, leaves .ipynb
        notebook_name = notebook_path.stem  # e.g. "01_example_notebook_interactive"
        yield {
            "name": notebook,
            "actions": [
                """python -c "import sys; from datetime import datetime; print(f'Start """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                mv(notebook_path, OUTPUT_DIR),
                """python -c "import sys; from datetime import datetime; print(f'End """ + notebook + """: {datetime.now()}', file=sys.stderr)" """,
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "targets": [
                OUTPUT_DIR / f"{notebook_name}.html",
                OUTPUT_DIR / notebook_path.name,  # the executed notebook the site shows
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
        }
# fmt: on

###############################################################
## Task below is for LaTeX compilation
###############################################################


def task_compile_latex_docs():
    """Compile the LaTeX report to a PDF"""
    # The report typesets a placeholder for any table that doesn't exist yet, so
    # it compiles from a fresh clone. It depends on REPORT_TABLES, the tables whose
    # subtask is in default_tasks: adding a subtask there adds its table here.
    file_dep = ["./reports/report.tex", *REPORT_TABLES]
    targets = ["./reports/report.pdf"]

    return {
        "actions": [
            "latexmk -xelatex -interaction=nonstopmode -halt-on-error -cd ./reports/report.tex",  # Compile
            "latexmk -xelatex -halt-on-error -c -cd ./reports/report.tex",  # Clean
        ],
        "targets": targets,
        "file_dep": file_dep,
        "clean": True,
    }

sphinx_targets = [
    "./docs/index.html",
]


def chartbook_paths(toml_path="./chartbook.toml"):
    """Every notebook, dataframe and chart path that ``chartbook.toml`` lists.

    The site shows these files, so it must rebuild when one changes. chartbook.toml
    writes them relative to the repo (``./_data/...``, ``./_output/...``); they are
    mapped onto DATA_DIR and OUTPUT_DIR so that they match the targets of the tasks
    that write them, and doit runs those tasks before the site. Every path listed
    must be built by a task in default_tasks, or the site task stops on a missing
    file.
    """
    import tomllib

    with open(toml_path, "rb") as f:
        book = tomllib.load(f)
    roots = {"_data": Path(DATA_DIR), "_output": Path(OUTPUT_DIR)}
    paths = []
    for section in ("notebooks", "dataframes", "charts"):
        for entry in book.get(section, {}).values():
            parts = Path(entry["path"]).parts
            root = roots.get(parts[0])
            paths.append(root.joinpath(*parts[1:]) if root else Path(entry["path"]))
    return paths


def task_build_chartbook_site():
    """Compile Sphinx Docs"""
    notebook_scripts = [
        Path(notebook_tasks[notebook]["path"])
        for notebook in notebook_tasks.keys()
    ]
    file_dep = [
        "./README.md",
        "./chartbook.toml",
        *notebook_scripts,
        *chartbook_paths(),
    ]

    return {
        "actions": [
            "chartbook docs build -f",
        ],  # Use docs as build destination
        "targets": sphinx_targets,
        "file_dep": file_dep,
        "task_dep": [
            "run_notebooks",
        ],
        "clean": True,
    }


def task_publish():
    """Publish the built site to GitHub Pages (not a default task; run on purpose)"""
    return {
        "actions": ["python ./src/publish_site.py"],
        "task_dep": ["build_chartbook_site"],
        "verbosity": 2,
    }


## The replication tests: our tables against the paper's numbers.
REPLICATION_TESTS = "src/test_replication.py"


def task_run_pytest():
    """Run the unit tests (a failure stops doit), then report the replication tests

    The two kinds of test fail for different reasons. A unit test that fails is a
    bug, so doit stops. A replication test that fails is a finding to report
    (CLAUDE.md rule 5): some fail by design, such as Table 1's OIS rows without
    Bloomberg data. So they run separately, their failures are listed (``-rf``) and
    saved to ``replication_results.xml``, and doit carries on. Only a crash of the
    replication run itself (no results at all) stops doit.
    """
    src_py_files = list(Path("./src").glob("*.py"))
    test_output = OUTPUT_DIR / "pytest_results.xml"
    replication_output = OUTPUT_DIR / "replication_results.xml"

    def run_pytest():
        import subprocess

        unit = subprocess.run(
            ["pytest", f"--ignore={REPLICATION_TESTS}", f"--junitxml={test_output}"],
        )
        if unit.returncode != 0:
            # Remove the XML so doit won't consider the target up-to-date
            Path(test_output).unlink(missing_ok=True)
            raise RuntimeError(f"unit tests failed with exit code {unit.returncode}")

        replication = subprocess.run(
            ["pytest", REPLICATION_TESTS, "-rf", f"--junitxml={replication_output}"],
        )
        # pytest exits with 0 if every test passed and 1 if some failed; anything
        # else means the run itself broke (an error, an interruption, no tests).
        if replication.returncode not in (0, 1):
            Path(replication_output).unlink(missing_ok=True)
            raise RuntimeError(
                f"replication tests did not run: exit code {replication.returncode}"
            )
        if replication.returncode == 1:
            print(
                "[run_pytest] some replication tests fail: findings to report, "
                f"not a doit failure. Details: {replication_output}"
            )

    return {
        "actions": [run_pytest],
        "targets": [test_output, replication_output],
        "file_dep": [*src_py_files, *REPLICATION_TABLES],
        "clean": True,
        "verbosity": 2,
    }
