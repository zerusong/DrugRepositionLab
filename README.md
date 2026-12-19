# 药物重定位实验室 DrugRepositionLab

一个基于 RDKit、Meeko 和 AutoDock Vina 的本地药物重定位分析平台，支持靶点预测、疾病关联分析、分子对接与三维可视化，无需编程基础即可在浏览器中操作。适合药学、兽医学、生物信息学专业的学生做教学与课程实验。

> English summary: DrugRepositionLab is a local, browser-based drug repurposing toolkit built on RDKit, Meeko and AutoDock Vina. It reads small-molecule SDF and receptor PDB files, predicts candidate targets by Morgan-fingerprint similarity against the Broad Institute Drug Repurposing Hub, surfaces disease associations, and runs AutoDock Vina docking with 3D visualization. It is a teaching-oriented tool for non-commercial research and education, not a clinically validated drug discovery platform.

## 功能

- 药物分子结构读取与可视化（SDF / PDB）
- 基于 Morgan 指纹相似度的靶点预测排名
- 药物重定位与疾病关联分析（靶点、适应症关键词）
- 蛋白质活性口袋定位（共晶配体中心或手动输入中心）
- AutoDock Vina 分子对接（配体制备、受体制备、构象结果表）
- 三维构象展示与结果分析（3Dmol.js）
- 每次任务单独保存到 `results/`，命令行排名保存为带时间的 CSV

## 安装

需要 Python 3.10+（Windows 为主，也可在其他系统用命令行运行）。

```bash
pip install -r requirements.txt
```

另外需要 AutoDock Vina 可执行文件：从 https://github.com/ccsb-scripps/AutoDock-Vina/releases 下载 Windows 版，将 `vina.exe` 放到项目根目录（与 `lab.py` 同级）。Vina 采用 Apache License 2.0，许可文本见 `licenses/Vina-LICENSE.txt`。

## 下载参考数据库（必需，仓库不附带）

靶点预测与疾病关联依赖 Broad Institute 的 Drug Repurposing Hub 数据（2020-03-24 版）。该数据仅限非商业用途，因此本仓库不直接分发，请自行从官方下载：

- drug 表：https://s3.amazonaws.com/data.clue.io/repurposing/downloads/repurposing_drugs_20200324.txt
- sample 表：https://s3.amazonaws.com/data.clue.io/repurposing/downloads/repurposing_samples_20200324.txt

下载后改名为 `drugs.txt` 和 `samples.txt`，放入 `predict/` 文件夹。

## 使用

### 网页界面（推荐）

```bash
python server.py
```

浏览器打开启动窗口显示的本机地址。Windows 用户也可双击 `启动计算版.cmd`（便携版需自备 `py/` 运行时，源码版请直接用上面的命令）。

1. 把小分子 SDF 和受体 PDB（或刚性受体 PDBQT）放进 `raw/`，点击刷新并选择文件。每份 SDF 读取首个分子。
2. 读取分子、运行预测。点击排名行进入疾病线索，支持多个靶点及英文适应症关键词。
3. 自行确认受体的物种、结构、口袋与靶点匹配。选择蛋白链及需保留的离子或辅因子，定位配体自动移除；没有共晶配体时输入经确认的中心。
4. 配体需为单一小分子，事先确认盐型、立体化学及质子化状态。默认保留 SDF 电荷，ETKDGv3 重建构象，MMFF94 或 UFF 优化。
5. 点击制备，再运行 Vina。每次任务单独保存到 `results/`，构象表列出最近重原子距离。

### 命令行

```bash
python source.py drug            # 默认读取 raw/drug.sdf 做靶点预测
python predict/rank.py drug      # 排名结果保存到 predict/ 下带时间的 CSV
python source.py pdb             # 查看 raw/ 中的 PDB 信息
python dock/prep.py              # 对接文件制备
python dock/check.py 任务编号 --run
```

详细操作见 `使用说明.txt` 与 `docs/药物重定位实验室使用手册.pdf`。

## 示例：塞来昔布 Celecoxib

`raw/` 中附带完整复现案例：

- `drug.sdf` / `2662.sdf`：塞来昔布（PubChem CID 2662）结构
- `3HS4.pdb`、`1OQ5.pdb`：人碳酸酐酶 II 复合物结构，来自 RCSB PDB（https://www.rcsb.org），公开结构
- `predict/targets_morgan.csv`、`predict/targets_path.csv`：塞来昔布靶点预测的示例输出（派生排名结果，第一名均为 PTGS2 / COX-2，与已知药理一致）

下载数据库后运行 `python source.py drug` 即可复现排名。

## 目录结构

```
lab.py            核心计算逻辑（预测、制备、对接）
server.py         本地网页服务
source.py         命令行入口
predict/          靶点预测（rank.py；drugs.txt / samples.txt 需自行下载）
dock/             对接制备与检查脚本
web/              网页界面（index.html、app.js、3Dmol-min.js）
raw/              示例输入（塞来昔布 SDF、PDB 结构）
docs/             使用手册（docx / pdf）
licenses/         第三方许可（Vina、3Dmol.js）
```

## 第三方组件与引用

- [RDKit](https://www.rdkit.org/)、[Meeko](https://github.com/forlilab/Meeko)、[NumPy](https://numpy.org/)
- [AutoDock Vina](https://vina.scripps.edu/)：Trott & Olson, J Comput Chem 2010, DOI 10.1002/jcc.21334；Eberhardt et al., J Chem Inf Model 2021, DOI 10.1021/acs.jcim.1c00203
- [3Dmol.js](https://3dmol.csb.pitt.edu/)：三维可视化，许可见 `licenses/3Dmol-LICENSE.txt`
- Drug Repurposing Hub 数据：Corsello SM, et al. Nature Medicine 2017;23(4):405-408. DOI 10.1038/nm.4306。数据仅供非商业研究使用，请勿用于临床决策。

## 定位与免责声明

本项目为教学型药物分子设计开源平台，靶点预测算法较基础，未经完整临床验证，不应宣传为经过科研验证的专业药物发现平台。预测与对接结果仅供非商业教学研究参考，不能替代实验验证与临床判断。

## 许可

本项目自有代码采用 MIT License，见 `LICENSE`。第三方组件与数据遵循各自许可。
