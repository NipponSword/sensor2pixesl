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