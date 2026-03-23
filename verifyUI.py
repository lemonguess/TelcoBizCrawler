#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time    : 2024/12/28 17:40
@Author  : lxc
@File    : verifyUI.py
@Desc    :

"""
from PyInstaller.compat import machine

from utils.desUtil import Register
import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QTextEdit


class LicenseValidator(QWidget):
    def __init__(self):
        super().__init__()
        self.register = Register()
        self.initUI()


    def initUI(self):
        # 设置窗口标题和大小
        self.setWindowTitle('激活码校验')
        self.setGeometry(100, 100, 300, 200)

        # 创建布局
        layout = QVBoxLayout()
        # 创建文本输出框并设置示例文字
        self.label1 = QLabel('您的本地机器码:')
        self.text_output = QTextEdit(self)
        machine_code = self.register.getCombinNumber()
        self.text_output.setPlainText(machine_code)
        self.text_output.setReadOnly(True)  # 设置为只读
        # 设置输出框的高度与输入框相似
        self.text_output.setFixedHeight(25)  # 根据需要调整高度
        # 创建标签和输入框
        self.label = QLabel('请输入激活码:')
        self.input_line = QLineEdit(self)

        # 创建校验按钮
        self.check_button = QPushButton('校验激活码', self)
        self.check_button.clicked.connect(self.validate_license)

        # 将控件添加到布局中
        layout.addWidget(self.label1)
        layout.addWidget(self.text_output)  # 添加文本输出框到布局中
        layout.addWidget(self.label)
        layout.addWidget(self.input_line)
        layout.addWidget(self.check_button)

        # 设置布局
        self.setLayout(layout)

    def validate_license(self):
        # 获取用户输入的激活码
        license_key = self.input_line.text()

        self.register.regist(license_key)

        if self.register.checkAuthored():
            print(1111)
            QMessageBox.information(self, '成功', '激活码验证成功！', QMessageBox.Ok)
        else:
            QMessageBox.warning(self, '失败', '无效的激活码请重试，或发送本地机器码至管理员处获取。', QMessageBox.Ok)


def main():
    app = QApplication(sys.argv)
    window = LicenseValidator()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
