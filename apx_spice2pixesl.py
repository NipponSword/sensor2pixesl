"""Merge Allpix2 (.apx) hits with SPICE front-end results into a pixesl stimuli CSV.

Inputs
    AP2 (.apx)   : event_id, column, row, charge, timestamp [ns], bx_id
    SPICE (.csv) : event_id, column, row, ToA_delay [ps], ToT [ps]
Output
    pixesl stimuli (.csv) : # BX, Col, Row, ToA [ps], ToT [ps], ChargeAPX, TimestampAPX [ps]

Hits are joined on (event_id, column, row). Hits that cannot be joined are
counted and logged instead of being dropped silently.
"""

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

KEYS = ["event_id", "column", "row"]
N_COLUMNS, N_ROWS = 28, 32  # SPARC matrix


@dataclass(frozen=True)
class MergeReport:
    """Hit counts before and after joining AP2 and SPICE."""

    n_ap2: int
    n_spice: int
    n_merged: int
    n_spice_unmatched: int
    n_spice_unmatched_if_row_major: int
    n_duplicate_ap2: int
    n_duplicate_spice: int

    def log(self):
        logger.info("AP2 hits                : %d", self.n_ap2)
        logger.info("SPICE hits              : %d", self.n_spice)
        logger.info("merged rows             : %d", self.n_merged)
        logger.info(
            "AP2 hits without SPICE  : %d (below threshold or not simulated)",
            self.n_ap2 - (self.n_spice - self.n_spice_unmatched),
        )
        if self.n_duplicate_ap2 or self.n_duplicate_spice:
            logger.warning(
                "Same (event_id, column, row) appears more than once "
                "(AP2: %d, SPICE: %d rows). These rows multiply in the join.",
                self.n_duplicate_ap2,
                self.n_duplicate_spice,
            )
        if self.n_spice_unmatched:
            logger.warning(
                "%d SPICE hits have no AP2 partner. If the SPICE pixel ID were "
                "row-major (x = id %% %d), %d would be unmatched.",
                self.n_spice_unmatched,
                N_COLUMNS,
                self.n_spice_unmatched_if_row_major,
            )
            if self.n_spice_unmatched_if_row_major < self.n_spice_unmatched:
                logger.warning(
                    "Row-major numbering matches more hits: sparc-spice "
                    "utils.id_to_xy (x = id // %d) likely disagrees with AP2.",
                    N_ROWS,
                )


def read_apx(file_path: Path) -> pd.DataFrame:
    """Read a PixESLWriter .apx file into one row per pixel hit."""
    sys.path.append(os.path.join(os.path.dirname(__file__), "build"))
    import pyapx  # pylint: disable=import-outside-toplevel

    events = pyapx.read_apx(str(file_path))
    df = pd.json_normalize(events, record_path=["records"], meta=["event_id"])
    df[KEYS] = df[KEYS].astype(int)
    df["timestamp"] = df["timestamp"].astype(float) * 1e3  # ns -> ps
    return df


def read_spice(file_path: Path) -> pd.DataFrame:
    """Read the netlist_reader result CSV of sparc-spice."""
    df = pd.read_csv(file_path)
    if df.empty:
        raise ValueError(f"{file_path} is empty")
    return df


def _count_unmatched(df_spice: pd.DataFrame, ap2_keys: pd.MultiIndex) -> int:
    spice_keys = pd.MultiIndex.from_frame(df_spice[KEYS])
    return int((~spice_keys.isin(ap2_keys)).sum())


def as_row_major(df_spice: pd.DataFrame) -> pd.DataFrame:
    """Re-decode SPICE pixel IDs as row-major instead of sparc-spice's column-major.

    sparc-spice decodes the netlist pixel ID as x = id // N_ROWS, y = id % N_ROWS.
    This rebuilds the ID and decodes it as x = id % N_COLUMNS, y = id // N_COLUMNS.
    """
    pixel_id = df_spice["column"] * N_ROWS + df_spice["row"]
    return df_spice.assign(column=pixel_id % N_COLUMNS, row=pixel_id // N_COLUMNS)


def check_merge(df_spice: pd.DataFrame, df_ap2: pd.DataFrame, n_merged: int) -> MergeReport:
    """Count hits lost in the join and test the other pixel-ID convention."""
    ap2_keys = pd.MultiIndex.from_frame(df_ap2[KEYS])
    return MergeReport(
        n_ap2=len(df_ap2),
        n_spice=len(df_spice),
        n_merged=n_merged,
        n_spice_unmatched=_count_unmatched(df_spice, ap2_keys),
        n_spice_unmatched_if_row_major=_count_unmatched(as_row_major(df_spice), ap2_keys),
        n_duplicate_ap2=int(df_ap2.duplicated(KEYS, keep=False).sum()),
        n_duplicate_spice=int(df_spice.duplicated(KEYS, keep=False).sum()),
    )


def merge_df(df_spice: pd.DataFrame, df_ap2: pd.DataFrame) -> tuple[pd.DataFrame, MergeReport]:
    """Join SPICE and AP2 hits and build the pixesl stimuli table."""
    merged = pd.merge(df_spice, df_ap2, on=KEYS, how="inner")
    report = check_merge(df_spice, df_ap2, len(merged))

    merged["ToA"] = merged["timestamp"].astype(int) + merged["ToA_delay"].astype(int)
    merged["ToT"] = merged["ToT"].astype(int)
    stimuli = merged[["event_id", "column", "row", "ToA", "ToT", "charge", "timestamp"]]
    stimuli.columns = ["# BX", "Col", "Row", "ToA", "ToT", "ChargeAPX", "TimestampAPX"]
    return stimuli, report


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apx", type=Path, required=True, help="PixESLWriter .apx file")
    parser.add_argument("--spice", type=Path, required=True, help="sparc-spice simulation_results.csv")
    parser.add_argument("--out-dir", type=Path, required=True, help="directory for the output CSVs")
    return parser.parse_args(argv)


def main(argv=None):
    logging.basicConfig(level=logging.INFO)
    args = parse_args(argv)

    df_ap2 = read_apx(args.apx)
    df_spice = read_spice(args.spice)
    stimuli, report = merge_df(df_spice, df_ap2)
    report.log()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    df_ap2.to_csv(args.out_dir / "ap2_out.csv", index=False)
    stimuli.to_csv(args.out_dir / "sparc_stimuli.csv", index=False)


if __name__ == "__main__":
    main()
