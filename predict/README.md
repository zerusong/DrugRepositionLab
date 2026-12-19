# predict 参考数据库下载说明

本目录的靶点预测需要 Broad Institute Drug Repurposing Hub 数据（2020-03-24 版）。
该数据仅限非商业用途，仓库不直接分发，请自行从官方下载：

- drug 表：https://s3.amazonaws.com/data.clue.io/repurposing/downloads/repurposing_drugs_20200324.txt
- sample 表：https://s3.amazonaws.com/data.clue.io/repurposing/downloads/repurposing_samples_20200324.txt

下载后改名为 `drugs.txt` 和 `samples.txt`，放到本目录（`predict/`）下即可。

引用：Corsello SM, et al. Nature Medicine 2017;23(4):405-408. DOI 10.1038/nm.4306
