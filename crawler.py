from DrissionPage import ChromiumPage, ChromiumOptions
from DrissionPage.errors import *
import threading
import random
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
        self.login_tab.get('https://www.baidu.com')

    def search_phone1(self, tab, phone_number="17733025080"):
        """按手机号进入详情页"""
        tab.get("http://proxy.crm.he.ctc.com:9500/crm/assist/vector?assist=index")
        tab.actions.click('#qryCustomerInputStr').input(phone_number)
        # tab.actions.click('#qryCustomerInputStr').input('13373000298')
        tab.actions.click('.glyphicon icon-maxsearch')
        # 判断是否为主成员
        try:
            is_main = tab.ele('xpath://*[@id="prod_inst_info"]').text
            if "主成员" not in is_main:
                raise NotMainError("非主成员")
        except Exception as e:
            logger.error(e)
        # 采集本页字段：
        meta = {}
        # 1.1 归属地
        try:
            if self.conf.get("归属地"):
                meta["归属地"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[2]/span[2]').text
        except Exception as e:
            logger.error(e)
        # 1.2 余额
        try:
            if self.conf.get("余额"):
                meta["余额"] = tab.ele('xpath://*[@id="custCostInfo_dccTotalBalanceAvl"]').text
        except Exception as e:
            logger.error(e)
        # 1.3 付费方式
        try:
            if self.conf.get("付费方式"):
                meta["付费方式"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[5]/span[2]').text
        except Exception as e:
            logger.error(e)
        # 1.4 入网时间
        try:
            if self.conf.get("入网时间"):
                meta["入网时间"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[3]/span[2]').text
        except Exception as e:
            logger.error(e)
        # 1.5 服务状态
        try:
            if self.conf.get("服务状态"):
                meta["服务状态"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[6]/span[2]').text
        except Exception as e:
            logger.error(e)
        # 1.6 副卡数量
        try:
            if self.conf.get("副卡数量"):
                side_deck_text = tab.ele('#edOrderItem101634070012').text
                meta["副卡数量"] = len(re.findall(r'副成员', side_deck_text))
        except Exception as e:
            logger.error(e)
        # 1.7 融合类型
        try:
            if self.conf.get("融合类型"):
                side_deck_text = tab.ele('#edOrderItem101634070012').text
                # if "宽带" in side_deck_text and "IPTV" in side_deck_text:
                #     meta["融合类型"] = "含宽带显示"
                # elif "宽带" in side_deck_text and "IPTV" not in side_deck_text:
                #     meta["融合类型"] = "含宽带和IPTV"
                # elif "宽带" not in side_deck_text and "IPTV" in side_deck_text:
                #     meta["融合类型"] = "含IPTV"
                # else:
                #     meta["融合类型"] = ""
                if "宽带" in side_deck_text:
                    meta["融合类型"] = "含宽带"
                else:
                    meta["融合类型"] = "单手机"
        except Exception as e:
            logger.error(e)
        # 2.获取用户画像
        iframe = tab.get_frame(2)
        # 2.1 光猫型号
        try:
            if self.conf.get("光猫型号"):
                meta["光猫型号"] = iframe.ele('text=光猫型号').next().text
        except Exception as e:
            logger.error(e)
        # 2.2 带宽
        try:
            if self.conf.get("带宽"):
                meta["带宽"] = iframe.ele('text=带宽').next().text
        except Exception as e:
            logger.error(e)
        # 2.3 近三月平均
        try:
            if self.conf.get("近3个月账户平均出账"):
                meta["近3个月账户平均出账"] = iframe.ele('text=近3个月账户平均出账').next().text
        except Exception as e:
            logger.error(e)
        # 3.采集主号码销售品信息
        try:
            main_phone_ele = tab.ele('#edOrderItem101634070012').ele('text:主成员').after(index=2)
            main_phone_frame = main_phone_ele.click.for_new_tab()
            main_phone_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
            main_phone_divs = main_phone_frame.ele('text=附属销售品').next().eles('xpath:div')
            all_info = []
            for main_phone_div in main_phone_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
                if not self.conf["主号码销售品信息"]:
                    all_info.append(main_phone_div.text)
                else:
                    for sale_info in self.conf["主号码销售品信息"]:
                        if sale_info in main_phone_div.text:
                            for not_sale_info in self.conf["主号码销售品信息-排除项"]:
                                if not_sale_info in main_phone_div.text:
                                    meta[f"主号码-{sale_info}"] = ""
                                    break
                                else:
                                    meta[f"主号码-{sale_info}"] = main_phone_div.text
            if not self.conf["主号码销售品信息"]:
                meta["主号码销售品信息"] = " | ".join(all_info)
        except Exception as e:
            logger.error(e)
        # 4.采集基础有线宽带销售品信息
        try:
            basic_wireline_ele = tab.ele('#edOrderItem101634070012').ele('text:基础有线宽带').after(index=2)
            basic_wireline_frame = basic_wireline_ele.click.for_new_tab()
            basic_wireline_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
            basic_wireline_divs = basic_wireline_frame.ele('text=附属销售品').next().eles('xpath:div')
            for basic_wireline_div in basic_wireline_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
                for sale_info in self.conf["宽带号销售品信息"]:
                    if sale_info in basic_wireline_div.text:
                        for not_sale_info in self.conf["宽带号销售品信息-排除项"]:
                            if not_sale_info in basic_wireline_div.text:
                                meta[f"宽带号码-{sale_info}"] = ""
                                break
                            else:
                                meta[f"宽带号码-{sale_info}"] = basic_wireline_div.text
        except Exception as e:
            logger.error(e)
        return meta

    def search_phone2(self, tab, phone_number="17733025080"):
        """余额管理"""
        meta = {}
        tab.get("http://proxy.crm.he.ctc.com:9500/portal-web/main/mainPage")
        # 点击关闭弹窗
        tab.actions.move_to('#bulletinBut').click()
        # 点击菜单
        tab.ele("xpath:/html/body/div[1]/div[4]/div[1]/ul/li/a/i").click()
        # 点击账务受理
        tab.ele("text:账务受理").click()
        # 点击现金缴费
        tab.ele('xpath://*[@id="main6-1"]/div[1]/a').click()
        # 获取iframe
        iframe = tab.get_frame(2)
        # 输入号码
        iframe.actions.click('text:请输入正确的号码').input(phone_number)
        # 确认查询
        tab.ele('text=查询').click()
        # 选择账号...
        # 解析
        # 采集本页字段：

        return meta
    def single_task(self, phone_number):
        print(f"执行号码任务：【{phone_number}】")
        tab1 = self.page.new_tab()
        tab2 = self.page.new_tab()
        tab1.get("https://www.baidu.com")
        tab2.get("https://www.baidu.com")
        time.sleep(5)
        tab1.close()
        tab2.close()
        print(f"执行号码任务：【{phone_number}】结束")
        meta = {}
        # del self.conf["table_name"]
        # del self.conf["browser"]
        # del self.conf["phone_list"]
        # del self.conf["并发进程数"]
        # del self.conf["每并发任务间隔时间"]
        for k, v in self.conf.items():
            if v:
                meta[k] = "test"
        self.store.process_item(item=meta)
        return
        tab1 = self.page.new_tab()
        try:
            meta1 = self.search_phone1(tab1, phone_number)
        except NotMainError:
            logger.error(f"号码【{phone_number}】非主成员，结束任务")
            return
        except Exception as e:
            logger.error(f"号码【{phone_number}】采集详情或销售品信息失败：\n{e}")
            meta1 = {}
        finally:
            tab1.close()
        tab2 = self.page.new_tab()
        try:
            meta2 = self.search_phone2(tab2, phone_number)
        except Exception as e:
            logger.error(f"号码【{phone_number}】采集余额信息失败：\n{e}")
            meta2 = {}
        finally:
            tab2.close()
        meta = meta1 | meta2
        meta["入库时间"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # todo 数据入库
        self.store.process_item(item=meta)

    def run(self):
        self.index = 0
        total = len(self.phone_number_list)
        while True:
            if self.index + self.concurrency < total:
                company_list = self.phone_number_list[self.index:self.index + self.concurrency]
            else:
                company_list = self.phone_number_list[self.index:]
            with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
                pool.map(self.single_task, company_list)
            if self.index > total:
                break
            self.index += self.concurrency
            time.sleep(self.interval)
        self.login_tab.close()


if __name__ == '__main__':
    browser_path = "./chrome/Chrome.exe"
    ChromiumOptions().set_browser_path(browser_path).save()
    # tab = Chromium().latest_tab



