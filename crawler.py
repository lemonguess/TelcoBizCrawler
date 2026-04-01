import json

from DrissionPage import ChromiumPage, ChromiumOptions
from DrissionPage.errors import *
from lxml import etree
from bs4 import BeautifulSoup
import time
from concurrent.futures import ThreadPoolExecutor
from future.backports.datetime import datetime
from utils.log_util import Logger
from utils.sqlUtil import ItemToSQLite
import re
logger = Logger().get_logger('log')
class NotMainError(Exception):
    pass
# 进入子页面
class Crawler:
    def __init__(self, *args, **kwargs):
        self.conf = args[0]
        self.update_signal = args[1] if len(args) > 1 else None
        self.index = 0
        browser_path = self.conf["browser"]
        ChromiumOptions().set_browser_path(browser_path).save()
        self.page = ChromiumPage()
        self.phone_number_list = self.conf["phone_list"]
        self.table_name = self.conf["table_name"]
        self.concurrency = self.conf["并发进程数"]
        self.interval = self.conf["每并发任务间隔时间"]
        self.store = ItemToSQLite(db_path="db.db", tb_name=self.table_name)
    def loggin(self):
        self.login_tab = self.page.latest_tab
        self.login_tab.get('http://proxy.crm.he.ctc.com:9500/portal-web/portal/login')

    def search_phone1(self, tab, phone_number="13373000298"):
        """按手机号进入详情页"""
        meta = {}
        meta["服务号码"] = phone_number
        tab.get("http://proxy.crm.he.ctc.com:9500/crm/assist/vector?assist=index")
        tab.wait.load_start()
        tab.actions.click('#qryCustomerInputStr').input(phone_number)
        tab.wait.load_start()
        tab.actions.click('.glyphicon icon-maxsearch')
        tab.wait.load_start()
        # 判断是否为主成员
        try:
            is_main = tab.ele('xpath://*[@id="prod_inst_info"]').text
            meta["用户角色"] = re.findall(r"【(.*?)】", is_main)[0]
        except NotMainError:
            raise NotMainError("非主成员")
        except Exception as e:
            logger.error(e)
            return meta
        # 采集本页字段：
        # 1.1 归属地
        try:
            meta["归属地"] = tab.ele('xpath://*[@id="customer"]/div[2]').text
        except Exception as e:
            logger.error(f"采集归属地失败: {e}")
        # 1.2 余额
        try:
            meta["余额"] = tab.ele('xpath://*[@id="custCostInfo_dccTotalBalanceAvl"]').text
        except Exception as e:
            logger.error(f"采集余额失败: {e}")
        # 1.3 一证五卡数
        try:
            meta["一证五卡数"] = tab.ele('xpath://*[@id="oneCertFiveCardNum"]/div[2]').text.strip()
        except Exception as e:
            logger.error(f"采集一证五卡数失败: {e}")
        # 1.4 入网时间
        try:
            if self.conf.get("入网时间"):
                raw_time = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[4]/span[2]').text
                if raw_time:
                    # 仅保留年月日
                    meta["入网时间"] = raw_time.split(" ")[0]
        except Exception as e:
            logger.error(e)
        # 1.5 服务状态
        try:
            if self.conf.get("服务状态"):
                meta["服务状态"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[7]/span[2]').text
        except Exception as e:
            logger.error(e)
        # 1.6 副卡数量
        try:
            if self.conf.get("套餐成员"):
                side_deck = tab.ele('xpath://*[@id="chooseAll"]').next()
                
                # 采集主套餐名称
                try:
                    main_pkg_ele = tab.ele('xpath://*[@id="chooseAll"]').text
                    if main_pkg_ele:
                        meta["主套餐名称"] = main_pkg_ele.split("\n")[0]
                    else:
                        meta["主套餐名称"] = ""
                except Exception as e:
                    logger.error(f"采集主套餐名称失败: {e}")
                    
                key_count = {}  # 记录重复键的次数：如 副成员:1, 基础有线宽带:2
                side_deck_list = side_deck.eles('@name=selectRowDiv')
                
                meta["是否将生效"] = "否"
                
                for item in side_deck_list:
                    # 提取 Key（左侧名称：基础有线宽带/主成员/副成员...）
                    key_text = item.ele('.col-md-3').text.strip()
                    key = re.sub(r'\s*将生效\s*', '', key_text).strip()
                    
                    if "主成员" == key:
                        if "将生效" in key_text or "将生效" in item.html:
                            meta["是否将生效"] = "是"
                            
                    # 提取 Value（右侧详情：宽带_xxx/手机_xxx...）
                    value = item.ele('.col-md-4').text.strip()
                    
                    if "_" in value:
                        value = value.split("_", 1)[1]
                    elif "＿" in value:
                        value = value.split("＿", 1)[1]

                    # 5. 处理重复Key（自动命名：副成员、副成员2、基础有线宽带、基础有线宽带2...）
                    if key in key_count:
                        key_count[key] += 1
                        new_key = f"{key}{key_count[key]}"
                    else:
                        key_count[key] = 1
                        new_key = key
                    # 存入字典
                    meta[new_key] = value
        except Exception as e:
            logger.error(e)
        # 2.获取用户画像
        iframe = tab.get_frame('xpath://iframe[contains(@src,"recommentSaleActivityPopupMain")]')
        # 2.1采集地址信息和片区信息
        try:
            # 点击 3*3视图 会新开一个标签页，这里使用 click.for_new_tab() 捕获新页面
            portrait_page = iframe.ele("text=3*3视图").click.for_new_tab()
            portrait_page.wait.load_start()
            
            # 在新页面中采集信息（根据您提供的截图，这部分信息在左侧，一般是文本包含方式）
            address_ele = portrait_page.ele('text=地址信息：').next()
            if address_ele:
                meta["地址信息"] = address_ele.text
            area_ele = portrait_page.ele('text=片区信息：').next()
            if area_ele:
                area_text = area_ele.text
                meta["片区信息"] = area_text
                
            # 采集完毕后关闭弹出的页面
            portrait_page.close()
        except Exception as e:
            logger.error(f"采集3*3视图地址信息失败: {e}")
            try:
                portrait_page.close()
            except:
                pass
        try:
            tag_list = iframe.eles('.user-tag-list')
            # 遍历提取 Key + Value
            for item in tag_list:
                # 提取左侧键（是否橙分期/近3个月账户平均出账...）
                key = item.ele('.text12 marginr12').text.strip()
                # 提取右侧值（否/140.13...）
                value = item.ele('.text12 floatr').text.strip()
                
                # 存入字典
                meta[key] = value
            # 获取所有活动面板标题（一共5个，对应活动1~5）
            container = iframe.ele('#accordion')
            heads = container.eles('.panel-heading')
            for idx, head in enumerate(heads, 1):
                # 提取活动标题
                act_title = head.ele('.panel-title').text.strip()
                title = act_title.split("\n")[0][1:].strip()
                # 组装成你要的格式
                suffix = f"{idx}" if idx > 1 else ""
                meta[f"活动信息{suffix}"] = title
        except Exception as e:
            logger.error(e)
        # 采集话费明细和套餐使用记录
        if self.conf.get("套餐使用查询", True) or self.conf.get("套餐费用明细", True):
            tab.ele('text=缴费').click()
            tab.wait.load_start()
            select_account_btn = tab.ele('xpath://*[@id="app"]/div/div[1]/div/div/section/div/div[2]/div[2]/div/div[2]/div/div[1]/span')
            if select_account_btn:
                youxiao_trs = tab.eles('xpath://*[@id="app"]/div/div[1]/div/div/section/div/div[2]/div[2]/div/div[2]/div/div[2]/div[1]/div[3]/table/tbody/tr')
                for youxiao_tr in youxiao_trs:
                    if "有效" in youxiao_tr.text:
                        youxiao_tr.ele('xpath://td[1]/div/label/span[1]/span').click()
                        tab.ele('xpath://*[@id="app"]/div/div[1]/div/div/section/div/div[2]/div[2]/div/div[2]/div/div[2]/div[2]/button').click()
                        break
                tab.wait.load_start()
            tab.ele('text=话费使用').click()
            tab.wait.load_start()
            month_labels = ["本月", "上月", "上上月"]
            current_text = ""
            for i in range(3):
                try:
                    tab.ele('text=查询月份').next().click()
                    time.sleep(0.5)
                    month_order = ["一月", "二月", "三月", "四月", "五月", "六月",
                                   "七月", "八月", "九月", "十月", "十一月", "十二月"]
                    if not current_text:
                        current_td = tab.ele(
                            'xpath://table[contains(@class,"el-month-table")]//td[contains(@class,"current") and contains(@class,"today")]')
                        current_text = current_td.ele('xpath://a').text.strip()
                    current_idx = month_order.index(current_text)
                    target_idx = current_idx - i
                    if target_idx >= 0:
                        # 同年，直接点
                        target_text = month_order[target_idx]
                        tab.ele(f'xpath://table[contains(@class,"el-month-table")]//a[text()="{target_text}"]').click()
                    else:
                        # 跨年：点 « 切换上一年，再点对应月份
                        final_idx = 12 + target_idx  # -1->11(十二月), -2->10(十一月)
                        target_text = month_order[final_idx]
                        # 点前一年按钮
                        tab.ele(
                            'xpath://div[contains(@class,"el-date-picker__header")]//button[@aria-label="前一年"]').click()
                        time.sleep(0.3)
                        tab.ele(f'xpath://table[contains(@class,"el-month-table")]//a[text()="{target_text}"]').click()
    
                    # 点击查询
                    tab.ele('xpath://*[@id="app"]/div/div[1]/div/div/section/div/div[2]/div[1]/div/div[4]/div/div[2]/div/form/div/div[3]/button').click()
                    label = month_labels[i]
                    time.sleep(1)
                    
                    if self.conf.get("套餐使用查询", True):
                        # 解析套餐使用查询记录
                        table_div = tab.ele("text=套餐使用查询记录").parent().next()
                        records = self.parse_package_usage(table_div.html)
                        meta[f"{label}-套餐使用查询记录"] = json.dumps(records, ensure_ascii=False)
    
                    if self.conf.get("套餐费用明细", True):
                        # 解析费用明细
                        table_div = tab.ele("text=费用明细").parent().next()
                        records = self.parse_fee_detail(table_div.html)
                        meta[f"{label}-费用明细"] = json.dumps(records, ensure_ascii=False)
    
                except Exception as e:
                    logger.error(f"采集{month_labels[i]}数据失败: {e}")
                    continue
            # 点击关闭
            tab.ele('xpath://*[@id="userQuickToPayDialog"]/div[2]/div/div[2]/div/div[1]/div[2]/button').click()
        # 3.采集主号码销售品信息
        try:
            main_phone_ele = tab.ele('xpath://*[@id="chooseAll"]').next().ele('.row package_list bglight_green').ele('#prodName')
            main_phone_frame = main_phone_ele.click.for_new_tab()
            meta["安装地址"] = main_phone_frame.ele('xpath://*[@id="acct-11"]/div/div[1]/div/table/tbody/tr[5]/td[3]/table/tbody/tr/td[2]').text

            try:
                # 余额、归属地等
                left_info = main_phone_frame.ele('.user-info-left')
                if left_info:
                    balance = left_info.ele('.font28 font-weight').text.strip()
                    belonging = left_info.ele('text=归属地：').parent().ele('.text14').text.strip()
                    one_cert_five_cards = left_info.ele('text=一证五卡数：').parent().ele('.text14').text.strip()
                    
                    if self.conf.get("余额", True):
                        meta["余额"] = balance
                    if self.conf.get("归属地", True):
                        meta["归属地"] = belonging
                    if self.conf.get("一证五卡数", True):
                        meta["一证五卡数"] = one_cert_five_cards

            except Exception as e:
                logger.error(f"采集余额、归属地等失败: {e}")

            main_phone_frame.ele('text=销售品信息').click()  # 点击销售品信息
            
            def extract_offers(offers, prefix, meta):
                if not offers:
                    meta[prefix] = "无"
                    return
                
                # 根据 prefix 判断当前是处理“主号码”还是“宽带号”的销售品
                includes = []
                excludes = []
                if "主号码" in prefix or "主成员" in prefix:
                    includes = self.conf.get("主号码销售品信息", [])
                    excludes = self.conf.get("主号码销售品信息-排除项", [])
                
                real_idx = 1
                for ele in offers:
                    name = ele.text.strip()
                    
                    # 遇到文本本身为“无”，或者遇到电视相关主套餐，则直接跳过
                    if not name or name == "无":
                        continue
                    if "主销售品" in prefix and any(kw in name.upper() for kw in ["电视", "IPTV", "天翼高清", "宽带视讯"]):
                        continue
                        
                    # 1. 命中原则（正选）：如果配置了包含关键词，且当前名称不包含任何一个关键词，则跳过
                    if includes and not any(kw in name for kw in includes):
                        continue
                        
                    # 2. 反选原则（排除）：如果配置了排除关键词，且当前名称包含其中任何一个，则跳过
                    if excludes and any(kw in name for kw in excludes):
                        continue
                        
                    suffix = f"{real_idx}" if real_idx > 1 else ""
                    try:
                        # 尝试获取包含名称和时间的父容器文本
                        container = ele.parent('tag:li') or ele.parent('tag:div') or ele.parent()
                        full_text = container.text.replace('\n', ' ').strip()
                        
                        meta[f"{prefix}_名称{suffix}"] = name
                        
                        # 提取时间 (YYYY-MM-DD)
                        dates = re.findall(r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}', full_text)
                        if len(dates) >= 1:
                            meta[f"{prefix}_生效时间{suffix}"] = dates[0]
                        if len(dates) >= 2:
                            meta[f"{prefix}_失效时间{suffix}"] = dates[1]
                            
                        real_idx += 1
                    except Exception as e:
                        logger.error(f"解析销售品失败: {e}")
                        meta[f"{prefix}_名称{suffix}"] = name
                        real_idx += 1
                        
                if real_idx == 1:
                    meta[prefix] = "无"

            section1 = main_phone_frame.ele(f'xpath://h5[contains(text(),"销售品信息（生效）")]/following::table[1]')
            if section1:
                main_offers = section1.eles('xpath:.//td[text()="主销售品"]/following-sibling::td//a[@name="offerName"]')
                extract_offers(main_offers, "主成员销售品信息（销售品信息生效）（主销售品）", meta)

                attr_offers = section1.eles('xpath:.//td[text()="附属销售品"]/following-sibling::td//a[@name="offerName"]')
                extract_offers(attr_offers, "主成员销售品信息（销售品信息生效）（附属销售品）", meta)

                account_offers = section1.eles('xpath:.//td[text()="账户优惠销售品"]/following-sibling::td//a')
                extract_offers(account_offers, "主成员销售品信息（销售品信息生效）（账户优惠销售品）", meta)

            section2 = main_phone_frame.ele(f'xpath://h5[contains(text(),"销售品信息（将生效）")]/following::table[1]')
            if section2:
                main_offers = section2.eles('xpath:.//td[text()="主销售品"]/following-sibling::td//a[@name="offerName"]')
                extract_offers(main_offers, "主成员销售品信息（销售品信息将生效）（主销售品）", meta)

                attr_offers = section2.eles('xpath:.//td[text()="附属销售品"]/following-sibling::td//a[@name="offerName"]')
                extract_offers(attr_offers, "主成员销售品信息（销售品信息将生效）（附属销售品）", meta)

                account_offers = section2.eles('xpath:.//td[text()="账户优惠销售品"]/following-sibling::td//a')
                extract_offers(account_offers, "主成员销售品信息（销售品信息将生效）（账户优惠销售品）", meta)


            # 话费返回记录
            # 财务信息：划拨历史
            if self.conf.get("划拨历史", True):
                main_phone_frame.ele('text=账务信息').click() # 点击财务信息
                time.sleep(2)
                main_phone_frame.ele('text=划拨历史').click()
                time.sleep(2)
                main_phone_frame.ele('text=提取密码').click()
                time.sleep(2)
                query_btn = main_phone_frame.ele('xpath://*[@id="app"]/div/div[1]/div/div/section/div/form/div[1]/div[4]/button')
                query_btn.click()
                search_container = main_phone_frame.ele('.searchContainer')
                if search_container:
                    table_body = main_phone_frame.ele('.el-table__body')
                    rows = main_phone_frame.eles('css:.el-table__body tr.el-table__row')
                    # 3. 自动读取表头（动态获取，不写死）
                    # ==========================
                    header_row = search_container.ele('.has-gutter')
                    headers = header_row.text.split("\n\t")
                    for idx, tr in enumerate(rows):
                        cells = tr.eles('css:.cell.el-tooltip')
                        if not cells:
                            continue
    
                        row_data = [c.text.strip() for c in cells]
    
                        # 遍历字段，逐个写入 meta，自动编号：0、1、2...
                        for field_idx, field_name in enumerate(headers):
                            suffix = f"{idx+1}" if idx > 0 else ""
                            key = f"话费_{field_name}{suffix}"  # 自动编号
                            meta[key] = row_data[field_idx] if field_idx < len(row_data) else ""
        except Exception as e:
            logger.error(e)
            logger.error("采集主号码销售品信息失败")
        finally:
            try:
                main_phone_frame.close()
            except:
                pass
        # 4.采集基础有线宽带销售品信息
        if self.conf.get("基础有线宽带销售品信息", True):
            try:
                basic_wireline_eles = tab.ele('xpath://*[@id="chooseAll"]').next().eles('text:基础有线宽带')
            except Exception:
                basic_wireline_eles = []
                
            bw_count = 0
            for bw_ele in basic_wireline_eles:
                if bw_count >= 2:
                    break
                bw_count += 1
                suffix = "" if bw_count == 1 else str(bw_count)
                
                for i in range(5):
                    try:
                        basic_wireline_btn = bw_ele.after().ele('#prodName')
                        basic_wireline_frame = basic_wireline_btn.click.for_new_tab()
                        basic_wireline_frame.ele('text=销售品信息').click()  # 点击销售品信息
                        
                        section1 = basic_wireline_frame.ele(f'xpath://h5[contains(text(),"销售品信息（生效）")]/following::table[1]')
                        if section1:
                            main_offers = section1.eles('xpath:.//td[text()="主销售品"]/following-sibling::td//a[@name="offerName"]')
                            extract_offers(main_offers, f"基础有线宽带{suffix}销售品信息（销售品信息生效）（主销售品）", meta)
    
                            attr_offers = section1.eles('xpath:.//td[text()="附属销售品"]/following-sibling::td//a[@name="offerName"]')
                            extract_offers(attr_offers, f"基础有线宽带{suffix}销售品信息（销售品信息生效）（附属销售品）", meta)
    
                            account_offers = section1.eles('xpath:.//td[text()="账户优惠销售品"]/following-sibling::td//a')
                            extract_offers(account_offers, f"基础有线宽带{suffix}销售品信息（销售品信息生效）（账户优惠销售品）", meta)
    
                        section2 = basic_wireline_frame.ele(f'xpath://h5[contains(text(),"销售品信息（将生效）")]/following::table[1]')
                        if section2:
                            main_offers = section2.eles('xpath:.//td[text()="主销售品"]/following-sibling::td//a[@name="offerName"]')
                            extract_offers(main_offers, f"基础有线宽带{suffix}销售品信息（销售品信息将生效）（主销售品）", meta)
    
                            attr_offers = section2.eles('xpath:.//td[text()="附属销售品"]/following-sibling::td//a[@name="offerName"]')
                            extract_offers(attr_offers, f"基础有线宽带{suffix}销售品信息（销售品信息将生效）（附属销售品）", meta)
    
                            account_offers = section2.eles('xpath:.//td[text()="账户优惠销售品"]/following-sibling::td//a')
                            extract_offers(account_offers, f"基础有线宽带{suffix}销售品信息（销售品信息将生效）（账户优惠销售品）", meta)
    
                        break
                    except Exception as e:
                        logger.error(e)
                        continue
                    finally:
                        try:
                            basic_wireline_frame.close()
                        except:
                            pass
            if bw_count == 0:
                logger.info("没有基础有限宽带业务信息")
        return meta
    def search_phone2(self, tab, phone_number="17733025080"):
        """余额管理"""
        meta = {}
        tab.get("http://proxy.crm.he.ctc.com:9500/portal-web/main/mainPage")
        tab.wait.load_start()
        try:
            tab.actions.move_to('#bulletinBut').click()
            tab.wait.load_start()
        except:
            pass
        # 点击菜单
        tab.ele("xpath:/html/body/div[1]/div[4]/div[1]/ul/li/a/i").click()
        tab.wait.load_start()
        # 点击账务受理
        tab.ele("text:账务受理").click()
        tab.wait.load_start()
        # 点击现金缴费
        tab.ele('xpath://*[@id="main6-1"]/div[1]/a').click()
        tab.wait.load_start()
        # 获取iframe
        for i in range(5):
            try:
                iframe = tab.get_frame("@src:payfee")
                # 输入号码
                iframe.actions.click("@placeholder=请输入号码").input(phone_number)
                tab.wait.load_start()
                # 确认查询
                iframe.actions.click("text=查询")
                tab.wait.load_start()
                break
            except Exception as e:
                time.sleep(2)
                continue
        try:
            rows = iframe.eles("@class=el-table__row")
            for row in rows:
                status = row.ele('xpath:td[5]').text  # 获取账户状态列的内容
                if status == '有效':
                    radio = row.ele('xpath:td[1]')  # 找到对应的勾选框
                    radio.click()  # 选中勾选框
                    break
            if rows:
                iframe.ele('text=确定').click()
        except Exception as e:
            logger.error(e)
            pass
        iframe.wait.load_start()
        # 点击话费使用
        iframe.ele('text=话费使用').click()
        iframe.wait.load_start()
        # 采集近三月信息
        # 获取当前月份的数字
        current_month = datetime.now().month
        # 中文月份映射表
        chinese_months = ["一月", "二月", "三月", "四月", "五月", "六月",
                          "七月", "八月", "九月", "十月", "十一月", "十二月"]
        current_today = chinese_months[current_month - 1]
        for i in range(3):
            iframe.ele('text=查询月份').next().click()
            iframe.wait.load_start()
            mon = iframe.ele(f"text={current_today}").parent(2).prev(i+1)
            mon_text = mon.text
            mon.click()
            # iframe.wait.load_start()
            iframe.eles("text=查询")[1].click()
            # iframe.wait.load_start()
            if self.conf["套餐使用查询"]:
                table_div = iframe.ele("text=套餐使用查询记录").parent().next()
                # meta[f"{mon_text}_套餐使用查询"] = table_div.html
                meta[f"{mon_text}_套餐使用查询"] = self.parse_html_to_json_1(table_div.html)
            if self.conf["套餐费用明细"]:
                table_div = iframe.ele("text=费用明细").parent().next()
                # meta[f"{mon_text}_套餐费用明细"] = table_div.html
                meta[f"{mon_text}_套餐费用明细"] = self.parse_html_to_json_2(table_div.html)
        return meta

    def parse_package_usage(self, html_content):
        """
        解析套餐使用查询记录表，正确处理 rowspan 合并单元格。
        返回列表，每个元素是一条完整记录的字典。
        """
        soup = BeautifulSoup(html_content, 'lxml')

        # 只取主表体（避免 el-table__fixed 里的镜像 tbody 重复）
        main_wrapper = soup.find('div', class_='el-table__body-wrapper')
        if not main_wrapper:
            return []

        rows = main_wrapper.select('tr.el-table__row')
        if not rows:
            return []

        # 列名顺序（跳过第0列radio，从第1列开始）
        col_names = ['销售品实例标识', '套餐名称', '销售品类型', '业务内容', '套餐包含', '实际使用', '剩余量']
        # 对应 td 索引（HTML里第0列是radio hidden，1~7是数据列）
        # rowspan 填充池：col_idx -> (剩余行数, 值)
        rowspan_pool = {}  # {col_idx: [remaining_rows, value]}

        # 每条"业务内容"行对应一条记录，rowspan 列的值从池里取
        results = []

        for tr in rows:
            tds = tr.find_all('td', recursive=False)

            # 先填入 rowspan 池里已有的值，再插入本行新 td
            # 重建本行完整7列（col 1~7）
            full_row = {}  # col_idx(1-based) -> text

            # 填充 rowspan 延续的列
            for col_idx, pool_item in list(rowspan_pool.items()):
                full_row[col_idx] = pool_item[1]
                pool_item[0] -= 1
                if pool_item[0] <= 0:
                    del rowspan_pool[col_idx]

            # 填充本行新出现的 td（跳过 col 0 radio）
            # 需要按顺序插入到 full_row 的空位
            td_iter = iter(tds)
            for col_idx in range(0, 8):  # 0=radio, 1~7=数据
                if col_idx in full_row:
                    continue  # 被 rowspan 占用
                try:
                    td = next(td_iter)
                except StopIteration:
                    break

                text = td.get_text(strip=True)
                rowspan = int(td.get('rowspan', 1))

                if col_idx == 0:
                    # radio 列跳过
                    if rowspan > 1:
                        rowspan_pool[col_idx] = [rowspan - 1, text]
                    continue

                full_row[col_idx] = text
                if rowspan > 1:
                    rowspan_pool[col_idx] = [rowspan - 1, text]

            # 按 col_names 顺序组装记录（col 1=销售品实例标识 ... col 7=剩余量）
            record = {}
            for i, name in enumerate(col_names):
                record[name] = full_row.get(i + 1, '')

            results.append(record)

        # 去重
        seen = set()
        unique = []
        for r in results:
            key = tuple(r.items())
            if key not in seen:
                seen.add(key)
                unique.append(r)

        return unique

    def parse_fee_detail(self, html_content):
        """
        解析费用明细表（无 rowspan，简单提取）。
        返回列表，每个元素是一条记录字典，排除合计行。
        """
        soup = BeautifulSoup(html_content, 'lxml')

        # 提取表头
        headers = [th.get_text(strip=True) for th in soup.select('thead th')]

        results = []
        for tr in soup.select('tr.el-table__row, tr.el-table__row--striped, tr'): # Fallback to all tr if needed, but the original was just tr.el-table__row. The "合计" might be a special row. Wait, I will just remove the filter and see. Actually, let's keep it robust.
            cells = tr.find_all('td', recursive=False)
            if not cells:
                continue
            
            # 检查是否是合计行
            is_total = False
            for cell in cells:
                if "合计" in cell.get_text(strip=True):
                    is_total = True
                    break
                    
            if is_total:
                # 提取数字
                total_val = ""
                for cell in reversed(cells):
                    val = cell.get_text(strip=True)
                    if val and val != "合计" and val != "合计:":
                        total_val = val
                        break
                row = {"费用类型": "合计", "费用": total_val}
                results.append(row)
                continue

            row = {headers[i]: cells[i].get_text(strip=True) for i in range(min(len(headers), len(cells)))}

            # 正常行如果号码为空则可能是脏数据，跳过
            if not row.get('号码', '').strip() and not is_total:
                continue

            results.append(row)

        return results
    def single_task(self, phone_number):
        logger.info(f"执行号码任务：【{phone_number}】")
        for i in range(5):
            try:
                tab1 = self.page.new_tab()
                meta = self.search_phone1(tab1, phone_number)
                break
            except NotMainError:
                logger.error(f"号码【{phone_number}】非主成员，结束任务")
                self.store.process_item(item={"手机号":phone_number, "用户角色":"非主成员"})
                if self.update_signal:
                    self.update_signal.emit()
                return
            except Exception as e:
                meta = {"手机号": phone_number}
                logger.error(f"号码【{phone_number}】采集详情或销售品信息失败,重试【{i+1}】次：\n{e}")
                continue
            finally:
                tab1.close()
        logger.info(f"号码【{phone_number}】采集详情信息成功")
        # logger.info(json.dumps(meta1, ensure_ascii=False, indent=4))
        # for i in range(10):
        #     try:
        #         tab2 = self.page.new_tab()
        #         meta2 = self.search_phone2(tab2, phone_number)
        #         break
        #     except Exception as e:
        #         logger.error(f"号码【{phone_number}】采集余额信息失败,重试【{i+1}】次：\n{e}")
        #         meta2 = {}
        #         continue
        #     finally:
        #         tab2.close()
        # logger.info(f"号码【{phone_number}】采集余额信息成功...")
        # meta = meta1 | meta2
        # logger.info(f"号码【{phone_number}】汇总信息:::")
        meta["入库时间"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info(json.dumps(meta, ensure_ascii=False, indent=4))
        # todo 数据入库
        self.store.process_item(item=meta)
        # 触发 UI 刷新信号
        if self.update_signal:
            self.update_signal.emit()

    def run(self):
        self.index = 0
        total = len(self.phone_number_list)
        
        # 包装函数，用于在启动单任务前增加 1 秒延迟
        def delayed_single_task(task_args):
            idx, phone_number = task_args
            # 批次内不同任务错开启动，避免瞬间并发过高（每个任务启动间隔 1 秒）
            if idx > 0:
                time.sleep(idx * 1)
            self.single_task(phone_number)

        while True:
            if self.index + self.concurrency < total:
                company_list = self.phone_number_list[self.index:self.index + self.concurrency]
            else:
                company_list = self.phone_number_list[self.index:]
                
            # 将索引和电话号码组合，以便计算延迟时间
            task_args_list = [(idx, phone) for idx, phone in enumerate(company_list)]
            
            with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
                pool.map(delayed_single_task, task_args_list)
            if self.index > total:
                break
            self.index += self.concurrency
            
            # 间隔时间逻辑：如果等于0，则随机 1~5 秒；如果大于0，则固定秒数
            if self.interval <= 0:
                import random
                sleep_time = random.randint(1, 5)
            else:
                sleep_time = self.interval
            
            logger.info(f"本批次并发任务完成，等待 {sleep_time} 秒后继续...")
            time.sleep(sleep_time)
        self.login_tab.close()
    def parse_html_to_json_1(self, html_content):
        soup = BeautifulSoup(html_content, 'lxml')
        # 查找所有表格行
        rows = soup.select('table.el-table__body tr.el-table__row')
        # 存储解析后的数据
        result = []
        # 遍历每一行，提取数据
        for i in range(0, len(rows)):
            cells = rows[i].find_all('td')
            if len(cells) >= 8:
                # 提取行中所有单元格的文本内容
                sales_id = cells[1].get_text(strip=True)
                package_name = cells[2].get_text(strip=True)
                sales_type = cells[3].get_text(strip=True)
                service_type_1 = cells[4].get_text(strip=True)
                included_1 = cells[5].get_text(strip=True)
                used_1 = cells[6].get_text(strip=True)
                remaining_1 = cells[7].get_text(strip=True)

                # 存储第一行数据
                result.append({
                    '销售品实例标识': sales_id,
                    '套餐名称': package_name,
                    '销售品类型': sales_type,
                    '业务内容': service_type_1,
                    '套餐包含': included_1,
                    '实际使用': used_1,
                    '剩余量': remaining_1
                })

                # 处理第二行（附加的业务内容）
                if i + 1 < len(rows):
                    next_cells = rows[i + 1].find_all('td')
                    if len(next_cells) >= 8:
                        service_type_2 = next_cells[4].get_text(strip=True)
                        included_2 = next_cells[5].get_text(strip=True)
                        used_2 = next_cells[6].get_text(strip=True)
                        remaining_2 = next_cells[7].get_text(strip=True)

                        # 存储第二行数据
                        result.append({
                            '销售品实例标识': sales_id,
                            '套餐名称': package_name,
                            '销售品类型': sales_type,
                            '业务内容': service_type_2,
                            '套餐包含': included_2,
                            '实际使用': used_2,
                            '剩余量': remaining_2
                        })

        # 去重步骤：将列表中的字典转换为集合，然后再转换回列表
        unique_result = []
        seen = set()
        for entry in result:
            entry_tuple = tuple(entry.items())
            if entry_tuple not in seen:
                seen.add(entry_tuple)
                unique_result.append(entry)
        # print(json.dumps(unique_result, ensure_ascii=False, indent=4))
        return json.dumps(unique_result, ensure_ascii=False)

    def parse_html_to_json_2(self, html_content):
        # 使用 BeautifulSoup 解析 HTML，提高兼容性
        # 解析HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        # 提取表头
        header_row = soup.find('thead').find_all('th')
        headers = [header.get_text(strip=True) for header in header_row]
        # 提取表格行
        rows = soup.find_all('tr')
        data = []
        # 遍历每一行，提取数据
        for row in rows:
            cells = row.find_all('td')
            if cells:  # 确保行不为空
                is_total = False
                for cell in cells:
                    if "合计" in cell.get_text(strip=True):
                        is_total = True
                        break
                
                if is_total:
                    # 提取数字
                    total_val = ""
                    for cell in reversed(cells):
                        val = cell.get_text(strip=True)
                        if val and val != "合计" and val != "合计:":
                            total_val = val
                            break
                    # 为了和表头对齐，我们可以直接找表头里哪个是费用相关的，或者简单追加字典
                    # 如果需要对应具体的列，可以使用类似 parse_fee_detail 的方式
                    entry = {"费用类型": "合计", "费用": total_val}
                    data.append(entry)
                    continue
                
                if 'el-table__row' in row.get('class', []):
                    entry = {headers[i]: cells[i].get_text(strip=True) for i in range(min(len(headers), len(cells)))}
                    data.append(entry)
                    
        # 转换为JSON格式
        json_output = json.dumps(data, ensure_ascii=False)
        return json_output

if __name__ == '__main__':
    browser_path = "./chrome/Chrome.exe"
    ChromiumOptions().set_browser_path(browser_path).save()
    # tab = Chromium().latest_tab



