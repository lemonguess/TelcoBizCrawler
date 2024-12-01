#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time    : 2024/11/28 16:45
@Author  : lxc
@File    : main.py
@Desc    :
"""
import json
import sys
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox, \
    QFileDialog, QComboBox, QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox


class MyApp(QWidget):
    def __init__(self):
        super().__init__()
        self.conf = {}
        self.init_ui()
        self.is_verify_input = False
        self.dictionary = {}  # 用来存储字典内容
        self.table_widget_data = {  # 用来显示字典内容的示例数据
            "余额": [100, 200, 300],
            "归属": ["A", "B", "C"],
            "套餐使用量-分钟": [10, 20, 30],
            "套餐使用量-流量": [500, 1000, 1500]
        }

    def init_ui(self):
        # 主布局
        main_layout = QVBoxLayout()
        # 左上角的 logo 部分
        self.setWindowIcon(QIcon('logo.ico'))
        # 勾选框区域: 同一行显示
        checkbox_layout = QHBoxLayout()

        self.conf['checkbox_balance'] = QCheckBox('余额')
        checkbox_layout.addWidget(self.conf['checkbox_balance'])
        self.conf['checkbox_belonging'] = QCheckBox('归属地')
        checkbox_layout.addWidget(self.conf['checkbox_belonging'])
        self.conf['checkbox_gpon'] = QCheckBox('光猫型号')
        checkbox_layout.addWidget(self.conf['checkbox_gpon'])
        self.conf['checkbox_bandwidth'] = QCheckBox('带宽')
        checkbox_layout.addWidget(self.conf['checkbox_bandwidth'])
        self.conf['checkbox_avg_3month'] = QCheckBox('近3月平均出账')
        checkbox_layout.addWidget(self.conf['checkbox_avg_3month'])
        self.conf['checkbox_additional_num'] = QCheckBox('副卡数量')
        checkbox_layout.addWidget(self.conf['checkbox_additional_num'])
        self.conf['checkbox_access_time'] = QCheckBox('入网时间')
        checkbox_layout.addWidget(self.conf['checkbox_additional_num'])
        self.conf['checkbox_usage_minutes'] = QCheckBox('套餐使用量-分钟')
        checkbox_layout.addWidget(self.conf['checkbox_usage_minutes'])
        self.conf['checkbox_usage_flow'] = QCheckBox('套餐使用量-流量')
        checkbox_layout.addWidget(self.conf['checkbox_usage_flow'])

        main_layout.addLayout(checkbox_layout)

        # 参数设置区域: 输入框和下拉框
        param_layout = QVBoxLayout()

        # 参数1: 输入框和标签
        param1_layout = QHBoxLayout()
        param1_label = QLabel('销售品信息:')
        param1_input = QLineEdit()
        param1_layout.addWidget(param1_label)
        param1_layout.addWidget(param1_input)
        param_layout.addLayout(param1_layout)

        # 参数2: 下拉框选择
        param2_layout = QHBoxLayout()
        param2_label = QLabel('参数2:')
        param2_combo = QComboBox()
        param2_combo.addItems(['选项1', '选项2', '选项3'])
        param2_layout.addWidget(param2_label)
        param2_layout.addWidget(param2_combo)
        param_layout.addLayout(param2_layout)

        main_layout.addLayout(param_layout)

        # 路径选择区域：输入框 + 按钮
        path_layout = QHBoxLayout()

        # 输入框，用来显示路径
        param3_label = QLabel('导入号码:')
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请输入文件路径或选择文件")
        path_layout.addWidget(param3_label)
        path_layout.addWidget(self.path_input)

        # 按钮：选择文件
        select_button = QPushButton('选择文件')
        select_button.clicked.connect(self.select_file)
        path_layout.addWidget(select_button)

        # 导入按钮
        import_button = QPushButton('确认导入')
        import_button.clicked.connect(self.import_file)
        path_layout.addWidget(import_button)

        main_layout.addLayout(path_layout)
        # 设置窗口布局
        self.setLayout(main_layout)
        self.setWindowTitle('弹出框示例')
        self.setGeometry(100, 100, 300, 200)

        # 按钮区域: 开始、查看进度、导出
        button_layout = QHBoxLayout()

        # 按钮1: 开始按钮
        start_button = QPushButton('开始')
        start_button.clicked.connect(self.on_start_button_click)
        button_layout.addWidget(start_button)

        # 按钮2: 查看进度按钮
        process_button = QPushButton('查看进度')
        process_button.clicked.connect(self.on_process_button_click)
        button_layout.addWidget(process_button)

        # 按钮3: 导出到Excel按钮
        export_button = QPushButton('导出到Excel')
        export_button.clicked.connect(self.on_export_button_click)
        button_layout.addWidget(export_button)

        main_layout.addLayout(button_layout)

        # 显示字典内容按钮
        show_dict_button = QPushButton('显示字典内容')
        show_dict_button.clicked.connect(self.show_dictionary)
        main_layout.addWidget(show_dict_button)

        # 显示字典内容区域：表格展示
        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(0)  # 初始时没有列
        self.table_widget.setRowCount(0)  # 初始时没有行
        main_layout.addWidget(self.table_widget)

        # 设置主布局
        self.setLayout(main_layout)
        self.setWindowTitle('电信业务查询系统')
        self.setGeometry(100, 100, 600, 400)

    # 开始按钮点击事件
    def on_start_button_click(self):
        print('开始按钮点击')
        # 参数检查
        if not self.is_verify_input:
            self.show_popup(msg="请先导入号码")
        else:
            print("开始采集...")
            # self.get_checked_status()

            print("电话列表：\n", self.conf['phone_list'])

    # 查看进度按钮点击事件
    def on_process_button_click(self):
        print('查看进度按钮点击')
        self.show_dictionary()  # 显示字典内容

    # 导出按钮点击事件
    def on_export_button_click(self):
        print('导出按钮点击')

    # 导入文件功能函数
    def import_file(self):
        # 获取当前路径输入框的内容
        file_path = self.path_input.text()
        if file_path:
            # 模拟导入字典内容
            print(f"确认导入文件：{file_path}")
            with open(file_path, 'r', encoding='utf-8') as f:
                self.conf["phone_list"] = f.readlines()
            self.is_verify_input = True
        else:
            print("路径为空，无法导入")

    def show_popup(self, msg="点击确定以关闭此窗口"):
        # 创建一个弹出框，包含确定按钮
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Information)
        msg_box.setWindowTitle("提醒")
        msg_box.setText(msg)
        msg_box.setStandardButtons(QMessageBox.Ok)
        # 使用exec_()确保弹窗在关闭后继续恢复主程序状态
        msg_box.exec_()

    # 路径选择按钮的事件处理函数
    def select_file(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "选择文件", "", "所有文件 (*)", options=options)
        if file_path:
            # 显示选择的文件路径到输入框
            self.path_input.setText(file_path)

    # 显示字典内容函数
    def show_dictionary(self):
        if self.dictionary:
            # 提取字典的键 (表头)
            keys = list(self.dictionary.keys())

            # 获取表格的行数 (假设每个字典字段的值长度相同)
            rows = len(next(iter(self.dictionary.values()))) if keys else 0

            # 如果当前表格的列数小于字典的 key 数量，更新列数和表头
            if self.table_widget.columnCount() < len(keys):
                self.table_widget.setColumnCount(len(keys))  # 设置列数
                self.table_widget.setHorizontalHeaderLabels(keys)  # 设置表头

            # 更新表格内容
            for i, key in enumerate(keys):
                values = self.dictionary.get(key, [])
                for j in range(rows):
                    # 如果需要，调整行数
                    if j >= self.table_widget.rowCount():
                        self.table_widget.insertRow(j)
                    # 在表格中填充数据
                    self.table_widget.setItem(j, i, QTableWidgetItem(str(values[j])))

        else:
            print("字典为空，无法显示")
            self.table_widget.setRowCount(0)
            self.table_widget.setColumnCount(0)

    # 获取勾选框的状态
    def get_checked_status(self):
        # 获取每个勾选框的勾选状态
        balance_checked = self.conf['checkbox_balance'].isChecked()
        belonging_checked = self.conf['checkbox_belonging'].isChecked()
        minutes_checked = self.conf['checkbox_usage_minutes'].isChecked()
        flow_checked = self.conf['checkbox_usage_flow'].isChecked()

        # 输出勾选状态
        print(f"余额: {'已勾选' if balance_checked else '未勾选'}")
        print(f"归属: {'已勾选' if belonging_checked else '未勾选'}")
        print(f"套餐使用量-分钟: {'已勾选' if minutes_checked else '未勾选'}")
        print(f"套餐使用量-流量: {'已勾选' if flow_checked else '未勾选'}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = MyApp()
    ex.show()
    sys.exit(app.exec_())
