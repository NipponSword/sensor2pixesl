import sys
import os
import logging
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), 'build'))
import pyapx

logging.basicConfig(level=logging.INFO)

# --- Variables ---

# File path to test
TEST_FILE = "test/test.apx"

# File path to ".apx" file and ".csv" file
DATA_NAME = "3GeVeBeam_3GHz_100k"
AP2_OUT = f"/home/teramoto/maps/sparc/allpix/output/{DATA_NAME}/PixESLWriter/sparc/sparc_beam.apx"
SPICE_OUT = f"/home/teramoto/maps/sparc/spice/output/netlist_reader/{DATA_NAME}/simulation_results.csv"

# AP2_OUT   including event_id, column, row, charge, timestamp(ns), bx_id
# SPICE OUT including event_id, column, row, ToA_delay(ps), ToT(ps)
# PIXESL IN including BX, Col, Row, ToA(ps), ToT(ps)

# ----------------------------------------------------------
def read_apx(file_path, test=False):
    events = pyapx.read_apx(file_path)

    if test:
        print ("--- TEST ---")
        for i in range(10):
            print(f"==========================================================")
            print(f"EVENT {events[i]['event_id']}")
            print(f"Records : {events[i]['records']}")

    df = pd.json_normalize(
        events,
        record_path=['records'],
        meta=['event_id']
    )

    df['column'] = df['column'].astype(int)
    df['row'] = df['row'].astype(int)
    df['event_id'] = df['event_id'].astype(int)
    df['timestamp'] = df['timestamp'].astype(float) * 1e3

    logging.debug("DataFrame after reading .apx file:")
    logging.debug(df.head())
    
    return df

def read_csv(file_path):
    df = pd.read_csv(file_path)
    if df.empty:
        raise Exception("The CSV file is empty ...")
    return df

def merge_df(df_spice, df_ap2):
    merged_df = pd.merge(
        df_spice,
        df_ap2,
        left_on = ['event_id', 'column', 'row'],
        right_on = ['event_id', 'column', 'row'],
        how = 'inner'
    )

    merged_df['ToA'] = merged_df['timestamp'].astype(int) + merged_df['ToA_delay'].astype(int)
    logging.debug("Merged DataFrame after ToA calculation:")
    logging.debug(merged_df.head())

    merged_df = merged_df[['event_id', 'column', 'row', 'ToA', 'ToT', 'charge', 'timestamp']]
    logging.debug("Merged DataFrame after selecting relevant columns:")
    logging.debug(merged_df.head())
    
    merged_df['ToT'] = merged_df['ToT'].astype(int)
    merged_df.columns = ['# BX', 'Col', 'Row', 'ToA', 'ToT', 'ChargeAPX', 'TimestampAPX']
    logging.debug("Final Merged DataFrame with renamed columns:")
    logging.debug(merged_df.head())

    return merged_df

if __name__ == "__main__":
    df_spice = read_csv(SPICE_OUT)
    df_ap2 = read_apx(AP2_OUT)
    df_out = merge_df(df_spice, df_ap2)

    output_dir = f"./data/{DATA_NAME}/"
    os.makedirs(output_dir, exist_ok=True)
    df_ap2.to_csv(output_dir + "ap2_out.csv", index=False)
    df_out.to_csv(output_dir + "sparc_stimuli.csv", index=False)
