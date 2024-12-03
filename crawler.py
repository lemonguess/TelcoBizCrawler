from DrissionPage import ChromiumPage, ChromiumOptions
from DrissionPage.errors import *
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from utils.log_util import Logger
import re
logger = Logger().get_logger('log')
# tab.get('http://proxy.crm.he.ctc.com:9500/portal-web/portal/login')
# tab.get("http://proxy.crm.he.ctc.com:9500/crm/assist/vector?assist=index")
# # 点击关闭弹窗
# tab.actions.move_to('#bulletinBut').click()
# # 获取iframe
# iframe = tab('#ifrPage1017')
# # 输入手机号码
# iframe.actions.click('#qryCustomerInputStr').input('17733025080')
# # 确认搜索
# iframe.actions.click('.glyphicon icon-maxsearch')
# 进入子页面
class Crawler:
    def __init__(self, *args, **kwargs):
        conf = args[0]
        browser_path = conf["browser"]
        ChromiumOptions().set_browser_path(browser_path).save()
        self.page = ChromiumPage()
        self.main_url = "http://proxy.crm.he.ctc.com:9500/portal-web/main/mainPage"
    def loggin(self):
        login_tab = self.page.latest_tab
        # login_tab.get('http://proxy.crm.he.ctc.com:9500/portal-web/portal/login')
        login_tab.get('https://www.baidu.com')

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
                print("非主成员")
        except ElementNotFoundError:
            pass
        # 采集本页字段：
        meta = {}
        # 1.1 归属地
        try:
            meta["belong"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[2]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.2 余额
        try:
            meta["balance"] = tab.ele('xpath://*[@id="custCostInfo_dccTotalBalanceAvl"]').text
        except ElementNotFoundError:
            pass
        # 1.3 付费方式
        try:
            meta["payment_type"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[5]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.4 入网时间
        try:
            meta["access_time"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[3]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.5 服务状态
        try:
            meta["service_state"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[6]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.6 副卡数量
        try:
            side_deck_text = tab.ele('#edOrderItem101634070012').text
            meta["side_deck_num"] = len(re.findall(r'副成员', side_deck_text))
        except ElementNotFoundError:
            pass
        # 1.7 融合类型
        try:
            side_deck_text = tab.ele('#edOrderItem101634070012').text
            if "宽带" in side_deck_text and "IPTV" in side_deck_text:
                meta["fusion_type"] = "含宽带显示"
            elif "宽带" in side_deck_text and "IPTV" not in side_deck_text:
                meta["fusion_type"] = "含宽带和IPTV"
            else:
                meta["fusion_type"] = ""
        except ElementNotFoundError:
            pass
        # 2.获取用户画像
        iframe = tab.get_frame(2)
        # with open('iframe.html', 'w', encoding='utf-8') as f:
        #     f.write(iframe.html)
        # 2.1 光猫型号
        iframe.ele('text=光猫型号').next().text
        # 2.2 带宽
        iframe.ele('text=带宽').next().text
        # 2.3 近三月平均
        iframe.ele('text=近3个月账户平均出账').next().text
        # 3.采集主号码销售品信息
        main_phone_ele = tab.ele('#edOrderItem101634070012').ele('text:主成员').after(index=2)
        main_phone_frame = main_phone_ele.click.for_new_tab()
        with open('phone_page.html', 'w', encoding='utf-8') as f:
            f.write(main_phone_frame.html)
        main_phone_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
        main_phone_divs = main_phone_frame.ele('text=附属销售品').next().eles('xpath:div')
        for main_phone_div in main_phone_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
            print(main_phone_div.text)
        # 4.采集基础有线宽带销售品信息
        basic_wireline_ele = tab.ele('#edOrderItem101634070012').ele('text:基础有线宽带').after(index=2)
        basic_wireline_frame = basic_wireline_ele.click.for_new_tab()
        basic_wireline_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
        basic_wireline_divs = basic_wireline_frame.ele('text=附属销售品').next().eles('xpath:div')
        for basic_wireline_div in basic_wireline_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
            print(basic_wireline_div.text)

    def search_phone2(self, tab, phone_number="17733025080"):
        """余额管理"""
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
        meta = {}
        # 1.1 归属地
        try:
            meta["belong"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[2]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.2 余额
        try:
            meta["balance"] = tab.ele('xpath://*[@id="custCostInfo_dccTotalBalanceAvl"]').text
        except ElementNotFoundError:
            pass
        # 1.3 付费方式
        try:
            meta["payment_type"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[5]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.4 入网时间
        try:
            meta["access_time"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[3]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.5 服务状态
        try:
            meta["service_state"] = tab.ele('xpath://*[@id="userQuick"]/div/div[2]/div[6]/span[2]').text
        except ElementNotFoundError:
            pass
        # 1.6 副卡数量
        try:
            side_deck_text = tab.ele('#edOrderItem101634070012').text
            meta["side_deck_num"] = len(re.findall(r'副成员', side_deck_text))
        except ElementNotFoundError:
            pass
        # 1.7 融合类型
        try:
            side_deck_text = tab.ele('#edOrderItem101634070012').text
            if "宽带" in side_deck_text and "IPTV" in side_deck_text:
                meta["fusion_type"] = "含宽带显示"
            elif "宽带" in side_deck_text and "IPTV" not in side_deck_text:
                meta["fusion_type"] = "含宽带和IPTV"
            else:
                meta["fusion_type"] = ""
        except ElementNotFoundError:
            pass
        # 2.获取用户画像
        iframe = tab.get_frame(2)
        # with open('iframe.html', 'w', encoding='utf-8') as f:
        #     f.write(iframe.html)
        # 2.1 光猫型号
        iframe.ele('text=光猫型号').next().text
        # 2.2 带宽
        iframe.ele('text=带宽').next().text
        # 2.3 近三月平均
        iframe.ele('text=近3个月账户平均出账').next().text
        # 3.采集主号码销售品信息
        main_phone_ele = tab.ele('#edOrderItem101634070012').ele('text:主成员').after(index=2)
        main_phone_frame = main_phone_ele.click.for_new_tab()
        with open('phone_page.html', 'w', encoding='utf-8') as f:
            f.write(main_phone_frame.html)
        main_phone_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
        main_phone_divs = main_phone_frame.ele('text=附属销售品').next().eles('xpath:div')
        for main_phone_div in main_phone_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
            print(main_phone_div.text)
        # 4.采集基础有线宽带销售品信息
        basic_wireline_ele = tab.ele('#edOrderItem101634070012').ele('text:基础有线宽带').after(index=2)
        basic_wireline_frame = basic_wireline_ele.click.for_new_tab()
        basic_wireline_frame.ele('xpath://*[@id="accountTab1"]/li[3]/a').click()  # 点击销售品信息
        basic_wireline_divs = basic_wireline_frame.ele('text=附属销售品').next().eles('xpath:div')
        for basic_wireline_div in basic_wireline_divs.filter.displayed():  # 筛选出显示的元素列表并逐个打印文本
            print(basic_wireline_div.text)

    def single_task(self, phone_number):
        try:
            tab1 = self.page.new_tab()
            self.search_phone1(tab1, phone_number)
        except Exception as e:
            logger.error(f"号码【{phone_number}】采集详情或销售品信息失败：\n{e}")
        try:
            tab2 = self.page.new_tab()
            self.search_phone2(tab2, phone_number)
        except Exception as e:
            logger.error(f"号码【{phone_number}】采集余额信息失败：\n{e}")
    def run(self, phone_number_list:list, concurrency:int=10, interval:int=1):
        self.index = 0
        total = len(phone_number_list)
        while True:
            if self.index + concurrency < total:
                company_list = phone_number_list[self.index:self.index + concurrency]
            else:
                company_list = phone_number_list[self.index:]
            with ThreadPoolExecutor(max_workers=concurrency) as pool:
                pool.map(self.single_task, company_list)
            if self.index > total:
                break
            self.index += concurrency
            time.sleep(interval)


if __name__ == '__main__':
    browser_path = "./chrome/Chrome.exe"
    ChromiumOptions().set_browser_path(browser_path).save()
    tab = Chromium().latest_tab



