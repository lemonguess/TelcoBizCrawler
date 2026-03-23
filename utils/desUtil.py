# -*- coding: utf-8 -*-

import wmi
import base64
from pyDes import *
import hashlib


def calculate_md5(data: str) -> str:
    # 创建一个 md5 哈希对象
    md5_hash = hashlib.md5()

    # 更新哈希对象，传入字符串的字节表示
    md5_hash.update(data.encode('utf-8'))

    # 返回最终的 MD5 值，格式为十六进制字符串
    return md5_hash.hexdigest()

class Register:
    def __init__(self):
        self.Des_key = "abcdefgh"  # Key,需八位
        self.Des_IV = "\x11\2\x2a\3\1\x27\2\0"  # 自定IV向量

    # 获取硬件信息，输出macode
    # 1、CPU序列号（ID）  2、本地连接 无线局域网 以太网的MAC  3.硬盘序列号（唯一） 4.主板序列号（唯一）
    global s
    s = wmi.WMI()

    # cpu序列号
    def get_CPU_info(self):
        cpu = []
        cp = s.Win32_Processor()
        for u in cp:
            cpu.append(
                {
                    "Name": u.Name,
                    "Serial Number": u.ProcessorId,
                    "CoreNum": u.NumberOfCores
                }
            )
        return cpu

    # 硬盘序列号
    def get_disk_info(self):
        disk = []
        for pd in s.Win32_DiskDrive():
            disk.append(
                {
                    "Serial": s.Win32_PhysicalMedia()[0].SerialNumber.lstrip().rstrip(),  # 获取硬盘序列号，调用另外一个win32 API
                    "ID": pd.deviceid,
                    "Caption": pd.Caption,
                    "size": str(int(float(pd.Size) / 1024 / 1024 / 1024))
                }
            )
        return disk

    # mac地址（包括虚拟机的）
    def get_network_info(self):
        network = []
        for nw in s.Win32_NetworkAdapterConfiguration():
            if nw.MacAddress != None:
                network.append(
                    {
                        "MAC": nw.MacAddress,
                        "ip": nw.IPAddress
                    }
                )
        return network

    # 主板序列号
    def get_mainboard_info(self):
        mainboard = []
        for board_id in s.Win32_BaseBoard():
            mainboard.append(board_id.SerialNumber.strip().strip('.'))
        return mainboard

    # 由于机器码矿太长，故选取机器码字符串部分字符
    def getCombinNumber(self):
        a = self.get_network_info()
        b = self.get_CPU_info()
        c = self.get_disk_info()
        d = self.get_mainboard_info()
        machinecode_str = ""
        machinecode_str = machinecode_str + a[0]['MAC'] + b[0]['Serial Number'] + c[0]['Serial'] + d[0]
        # machinecode_str = machinecode_str.replace("_", "").replace(":", "")
        # selectIndex = [8, 10, 15, 16, 17, 30, 32, 38, 43, 46]
        # macode = ""
        # for i in selectIndex:
        #     macode = macode + machinecode_str[i]
        macode = calculate_md5(machinecode_str)[:30]
        return macode

    # DES+base64加密
    def Encryted(self, tr):
        k = des(self.Des_key, CBC, self.Des_IV, pad=None, padmode=PAD_PKCS5)
        EncryptStr = k.encrypt(tr)
        return base64.b32encode(EncryptStr)  # 转base64编码返回

    # 获取注册码，验证成功后生成注册文件
    def regist(self, key):
        # key = input('please input your register code:')

        # 由于输入类似“12”这种不符合base64规则的字符串会引起异常，所以需要增加输入判断
        if key:
            ontent = self.getCombinNumber()
            tent = bytes(ontent, encoding='utf-8')
            # 得到加密后机器码
            content = self.Encryted(tent)

            key_decrypted = bytes(key, encoding='utf-8')
            if content != 0 and key_decrypted != 0:
                if content != key_decrypted:
                    print("wrong register code, please check and input your register code again")
                    # self.regist()
                elif content == key_decrypted:
                    print("register succeed.")
                    # 读写文件要加判断
                    with open('register', 'w') as f:
                        f.write(key)
                        f.close()
                    return True
                else:
                    return False
            else:
                return False
        else:
            self.regist()
            return False

    # 打开程序先调用注册文件，比较注册文件中注册码与此时的硬件信息编码后是否一致
    def checkAuthored(self):
        ontent = self.getCombinNumber()
        tent = bytes(ontent, encoding='utf-8')
        # 获得加密后的机器码
        content = self.Encryted(tent)

        # 读写文件要加判断
        try:
            f = open('register', 'r')
            if f:
                key = f.read()
                if key:
                    key_decryted = bytes(key, encoding='utf-8')
                    if key_decryted:
                        if key_decryted == content:
                            print("register succeed.")
                            return True
                        else:
                            print('请重新输入注册码,或发送', ontent, '到管理员处获取注册码')
                            self.regist()
                    else:
                        self.regist()
                else:
                    self.regist()
            else:
                self.regist()

        except:
            print('请发送', ontent, '到管理员处获取注册码')
            # self.regist()


if __name__ == '__main__':
    register = Register()
    # print(register.get_disk_info())
    # print(register.get_network_info())
    # print(register.get_mainboard_info())
    # print(register.getCombinNumber())
    # print(register.Encryted(register.getCombinNumber()))
    # register.regist()
    # # 生成机器码
    # print(register.getCombinNumber())
    # # 检验
    # print(register.checkAuthored())
    # 生成注册码
    print(register.Encryted("69ecd901c2502f2b3eee738dee95ff"))