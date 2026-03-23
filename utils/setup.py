#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Time    : 2024/12/24 15:48
@Author  : lxc
@File    : setup.py
@Desc    :

"""
# setup.py
from setuptools import setup
from Cython.Build import cythonize

setup(
    ext_modules=cythonize("desUtil.pyx")
)
