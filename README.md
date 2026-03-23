## 电信业务查询系统（dianxinPro）

基于 PyQt5 的桌面工具，通过浏览器自动化登录电信 CRM，批量查询号码的账户信息、宽带信息、套餐使用及费用信息，并将结果保存至本地 SQLite 数据库和导出为 Excel。

---

## 项目结构概览

- `main.py`：主程序入口和图形界面，负责参数配置、任务启动、进度查看与导出  
  - 勾选需要采集的字段（余额、归属地、融合类型等）  
  - 配置并发进程数与任务间隔  
  - 选择导入号码文件与浏览器路径  
  - 启动采集、查看进度、刷新采集内容、导出到 Excel  
- `crawler.py`：核心采集逻辑  
  - 使用 `DrissionPage` 驱动浏览器（Chromium 内核）  
  - 登录电信 CRM，按号码进入详情页  
  - 采集基础信息、融合类型、宽带信息、套餐使用和费用明细等  
  - 按配置项（勾选框）决定采集字段  
  - 使用线程池按并发配置批量执行任务，并写入 SQLite
- `utils/`：工具模块  
  - `log_util.py`：彩色日志与按日分割的本地日志文件  
  - `sqlUtil.py`：SQLite 写入封装（`ItemToSQLite`）  
  - `models.py`：利用 SQLAlchemy 动态建表工具（`create_dynamic_table`）  
  - `create_new_table.py`：辅助创建采集结果表（当前逻辑在 `main.py` 中注释掉）  
  - `desUtil.py` / 相关编译产物：授权与加解密相关逻辑（供激活功能使用）
- `verifyUI.py`：激活码校验界面  
  - 调用 `utils.desUtil.Register` 获取机器码、校验激活码  
  - 可单独作为“授权工具”使用
- `db.db`：SQLite 数据库文件  
  - 采集结果按任务自动建表，表名为启动时的时间戳（例如 `2026-03-19 11:58:36`）  
- `config.json`：示例配置 / 运行过程中产生的配置文件  
  - 存放勾选字段、并发参数、浏览器路径、号码列表等信息  
- `main.spec`：PyInstaller 打包配置，用于将 `main.py` 打包为 Windows 可执行文件  
- `dist/`：打包生成的可执行文件目录  
  - `main.exe`：主程序打包结果  
  - `311/main.exe`：按不同 Python 版本或配置生成的可执行文件  
- `build/`：PyInstaller 打包中间文件目录  
- `license-control-with-rsa/`：授权算法示例工程（Java / Python / PyQt5）  
  - 内含 RSA 相关工具与说明 (`README.md`)  
- `test/`、`utils/build/` 等：测试脚本与 Cython 扩展编译产物

> 代码参考：  
> - [main.py](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/main.py)  
> - [crawler.py](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/crawler.py)  
> - [utils/log_util.py](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/utils/log_util.py)  
> - [utils/models.py](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/utils/models.py)  
> - [verifyUI.py](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/verifyUI.py)  
> - [main.spec](file:///d:/workspace/PartTimeJobs/Dianxin/dianxinPro/main.spec)

---

## 运行环境

- 操作系统：Windows（推荐，当前打包目标）  
- Python：3.x（需支持 PyQt5、DrissionPage 等依赖）  
- 浏览器：Chromium 内核浏览器（可以是独立的 `chrome.exe`，也可以是项目随附的便携版）  

### 主要第三方依赖（从源码运行时需要）

建议使用虚拟环境并手动安装以下依赖（根据实际环境调整版本）：  

```bash
pip install PyQt5 DrissionPage lxml beautifulsoup4 openpyxl sqlalchemy colorlog concurrent-log-handler
pip install pyinstaller cython
```

> 说明：仓库中已包含部分编译好的二进制文件（如 `utils/desUtil.pyd` 等），通常可以直接使用，无需重新编译。

---

## 源码启动方式

1. 进入项目根目录：

   ```bash
   cd d:\workspace\PartTimeJobs\Dianxin\dianxinPro
   ```

2. 安装依赖（见“运行环境”部分）。

3. 启动主程序界面：

   ```bash
   python main.py
   ```

4. 在图形界面中完成以下操作：
   - 勾选需要采集的字段（余额、归属地、付费方式、服务状态、光猫型号、带宽、近三月平均出账、副卡数量、融合类型、入网时间、套餐使用查询、套餐明细查询等）；  
   - 设置“并发进程数”和“每并发任务间隔时间（秒）”；  
   - 通过“导入号码”选择包含号码列表的文本文件（每行一个号码）；  
   - 通过“选择浏览器”指定 `chrome.exe` 路径（或其他兼容浏览器）；  
   - 点击“开始”按钮后，根据提示在浏览器中完成登录；  
   - 登录完成后确认开始采集，程序会按并发配置批量执行任务；  
   - 使用“查看进度”按钮查看当前采集进度；  
   - 使用“刷新采集内容”从 SQLite 数据库中加载最新结果到表格；  
   - 使用“导出到Excel”将当前表格数据导出为 `.xlsx` 文件。

5. 采集数据存储：
   - 数据会写入本地 `db.db` 数据库；  
   - 每次任务会使用启动时刻生成一个新的表名（形如 `YYYY-MM-DD HH:MM:SS`）；  
   - 界面中的“刷新采集内容”会按当前任务的表名查询并展示数据。

---

## 打包说明

项目使用 PyInstaller 进行打包，配置文件为根目录下的 `main.spec`。  

### 1. （可选）编译授权相关 Cython 模块

如果需要重新编译授权模块（通常用于 `verifyUI.py` / 授权功能），可在 `utils/` 目录下执行：

```bash
cd utils
python setup.py build_ext --inplace
```

> 仓库中已包含已编译好的 `.pyd` 文件，一般情况下可以跳过此步骤。

### 2. 打包主程序为 Windows 可执行文件

在项目根目录执行：

```bash
cd d:\workspace\PartTimeJobs\Dianxin\dianxinPro
pyinstaller main.spec
```

`main.spec` 中指定了：
- 入口脚本：`main.py`  
- 图标：`logo.ico`  
- 无控制台窗口（`console=False`）  

执行完成后：
- 打包结果在 `dist/` 目录下，主要为：`dist/main.exe`；  
- 中间构建文件在 `build/` 目录下。  

之后即可在目标机器上直接运行 `dist/main.exe`，无需安装 Python（需要目标环境具备可用浏览器及网络访问权限）。

### 3. 打包激活码校验工具（可选）

如需单独分发激活工具（`verifyUI.py`），可以参考以下命令打包：

```bash
pyinstaller -F -w -i logo.ico verifyUI.py
```

- `-F`：单文件打包  
- `-w`：窗口模式（不显示控制台）  
- `-i logo.ico`：使用项目自带图标  

打包完成后，生成的可执行文件同样位于 `dist/` 目录。

---

## 运行 dist 下的可执行文件

- 主程序：直接双击 `dist/main.exe` 即可启动图形界面，使用方式与源码运行一致；  
- 激活工具（如已打包）：双击对应 exe，按照界面提示复制本地机器码并输入激活码进行校验。  

> 建议优先使用已打包的 exe 在生产环境部署，开发调试时再使用 `python main.py` 运行源码。

