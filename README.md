# Read data from libapx

## How to install
```bash
# 1. pybind11がシステムにない場合はインストール（すでに環境にあればスキップ）
pip3 install pybind11
# またはOSのパッケージマネージャで: sudo apt install pybind11-dev
# 2. ビルド用ディレクトリの作成と移動
mkdir build
cd build
# 3. CMakeの設定とコンパイル
cmake ..
make
```

## How to use

```python
import pyapx

# Read the APX file
events = pyapx.read_apx("exchange.apx")

# Print the first event's records
print(events[0]["records"])
```
## Make pixesl stimuli from Allpix2 and SPICE

```bash
python3 apx_spice2pixesl.py \
    --apx   <allpix output>/PixESLWriter/sparc/sparc_beam.apx \
    --spice <sparc-spice output>/netlist_reader/<name>/simulation_results.csv \
    --out-dir data/<name>/
```

The log shows how many hits were joined. Hits that SPICE produced but that have no
Allpix2 partner are reported, together with how many would match if the SPICE pixel
ID were decoded row-major instead. If that number is smaller, the pixel numbering in
sparc-spice `utils.id_to_xy` disagrees with Allpix2.
