# TelcoBizCrawler (运营商业务爬虫)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![DrissionPage](https://img.shields.io/badge/DrissionPage-Web%20Automation-brightgreen)
![PyQt5](https://img.shields.io/badge/PyQt5-GUI-orange)

## 📖 项目简介 (Introduction)

**TelcoBizCrawler** 是一个基于 Python 和 DrissionPage 开发的高效自动化爬虫工具，专为批量查询和采集**电信/移动/联通/ 运营商用户的核心业务数据**而设计。
通过本系统，您可以实现**批量导入手机号码**，自动化执行复杂的页面穿梭、iframe 切换与表格解析，将庞杂的运营商业务数据转化为结构化信息。

适合需要进行运营商数据核查、套餐余量监控、用户画像分析等业务场景。

![采集结果展示](assets/dianxin.png)
![采集结果展示](assets/微信图片_20241128160233.png)

## ✨ 核心业务采集能力 (Key Features)

系统深入运营商核心业务办理与查询页面，重点实现了以下关键数据的自动化采集：

- **📦 套餐详情与基础业务**：主套餐名称、基础有线宽带明细、副卡成员结构、一证五卡数量等。
- **📋 套餐包含业务内容**：全面解析并拉取销售品信息（涵盖主销售品、附属销售品、账户优惠销售品等），剥离冗余数据。
- **⏳ 套餐生效及失效状态**：精准提取各项业务与销售品的**生效时间（YYYY-MM-DD）**与**失效时间**，并识别“是否将生效”等关键状态。
- **💰 套餐资费标准与历史账单**：自动化抓取近三个月套餐使用费用明细、话费划拨历史、账户余额状态及实际出账金额。
- **📊 套餐余量信息**：近三个月套餐使用记录分析，包含流量、语音的实际使用量、剩余量及溢出情况。
- **🏷️ 深度用户画像标签**：自动提取高价值画像标签（如：用户稳定性、是否5G终端、靓号抵消、最早协议到期、橙分期协议、光猫型号等）。
- **🚀 批量自动化查询**：支持**批量导入号码**文件，程序通过队列自动挂机执行，并将采集结果统一结构化写入 SQLite 数据库及 JSON 文件。

## 🛠️ 技术栈 (Tech Stack)

- **Python 3.10+**: 核心开发语言。
- **DrissionPage**: 强大的 Web 自动化工具，兼具 requests 的收发包速度与 Selenium 的浏览器控制功能，完美应对复杂的页面反爬与 iframe 嵌套。
- **PyQt5**: 构建直观、友好的本地桌面 GUI 界面，方便业务人员直接操作。
- **SQLite**: 轻量级数据库，用于数据的结构化落地与动态建表存储。

## 📂 界面展示 (Screenshots)

> 💡 **提示**：以下图片存放在项目的 `assets/` 目录下。

### 主操作界面
![主操作界面](assets/main_ui.png)

### 批量导入与采集过程
![批量采集过程](assets/crawler_process.png)


## 🚀 快速开始 (Quick Start)

### 1. 环境准备
推荐使用 Conda 创建独立的虚拟环境：
```bash
conda create -n dianxin_env python=3.10
conda activate dianxin_env
```

### 2. 安装依赖
请确保安装项目中列出的所有依赖库：
```bash
pip install -r requirements.txt
```

### 3. 启动项目
```bash
python main.py
```
在弹出的 GUI 界面中，导入待查询号码列表，配置好采集字段，点击“开始采集”即可。

### 4. 项目打包 (Build)
如果需要将程序打包为可执行的独立 Windows 应用程序 (`.exe`)，请先确保安装了 `pyinstaller`，然后在项目根目录下执行以下命令：
```bash
pyinstaller -F -w -i logo.ico main.py
```
> **参数说明：**
> - `-F`: 打包成一个独立的 exe 文件。
> - `-w`: 运行时不显示命令行控制台黑窗口（适用于 PyQt GUI 程序）。
> - `-i logo.ico`: 指定生成的 exe 文件的图标（请确保目录下有 `logo.ico` 文件）。

## 📝 开发与维护说明 (Development)
- **选择器更新**：由于运营商业务页面结构经常发生微调，爬虫代码中大量使用了 XPath 和 CSS 选择器（主要集中在 `crawler.py` 中）。若出现无法抓取的情况，请优先检查对应元素的定位规则是否发生变化。
- **反爬应对**：DrissionPage 在底层规避了大量 WebDriver 检测，但在高频批量查询时，建议控制并发请求频率。

## ⚠️ 免责声明 (Disclaimer)
本项目仅供学习与技术交流使用，请勿用于任何非法用途。数据采集行为需严格遵守当地法律法规及目标网站的服务条款。请确保您拥有合法授权来处理和查询相关业务数据。

## 联系我
- **邮箱**：lemon_guess@163.com
- **微信**：lemon_guess

![微信号](assets/wechat.jpg)
