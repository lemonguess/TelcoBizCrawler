from bs4 import BeautifulSoup

# HTML 代码
html_content = """<div class="searchContainer cm_div_shadow" style="width: 100%;"><div class="el-table el-table--fit el-table--border el-table--enable-row-transition el-table--small" style="width: 100%;"><div class="hidden-columns"><div></div> <div></div> <div></div> <div></div> <div></div> <div></div> <div></div> <div></div></div><div class="el-table__header-wrapper"><table cellspacing="0" cellpadding="0" border="0" class="el-table__header" style="width: 1537px;"><colgroup><col name="el-table_2_column_6" width="30"><col name="el-table_2_column_7" width="193"><col name="el-table_2_column_8" width="250"><col name="el-table_2_column_9" width="191"><col name="el-table_2_column_10" width="300"><col name="el-table_2_column_11" width="191"><col name="el-table_2_column_12" width="191"><col name="el-table_2_column_13" width="191"><col name="gutter" width="0"></colgroup><thead class="has-gutter"><tr class=""><th colspan="1" rowspan="1" class="el-table_2_column_6     is-hidden is-leaf" style="padding: 8px 0px !important;"><div class="cell"></div></th><th colspan="1" rowspan="1" class="el-table_2_column_7     is-leaf" style="padding: 8px 0px !important;"><div class="cell">销售品实例标识</div></th><th colspan="1" rowspan="1" class="el-table_2_column_8     is-leaf" style="padding: 8px 0px !important;"><div class="cell">套餐名称</div></th><th colspan="1" rowspan="1" class="el-table_2_column_9     is-leaf" style="padding: 8px 0px !important;"><div class="cell">销售品类型</div></th><th colspan="1" rowspan="1" class="el-table_2_column_10     is-leaf" style="padding: 8px 0px !important;"><div class="cell">业务内容</div></th><th colspan="1" rowspan="1" class="el-table_2_column_11     is-leaf" style="padding: 8px 0px !important;"><div class="cell">套餐包含</div></th><th colspan="1" rowspan="1" class="el-table_2_column_12     is-leaf" style="padding: 8px 0px !important;"><div class="cell">实际使用</div></th><th colspan="1" rowspan="1" class="el-table_2_column_13     is-leaf" style="padding: 8px 0px !important;"><div class="cell">剩余量</div></th><th class="gutter" style="width: 0px; display: none;"></th></tr></thead></table></div><div class="el-table__body-wrapper is-scrolling-none"><table cellspacing="0" cellpadding="0" border="0" class="el-table__body" style="width: 1537px;">...</table></div></div></div>"""

# 使用 BeautifulSoup 解析 HTML
soup = BeautifulSoup(html_content, 'html.parser')

# 提取表头
headers = [th.div.text.strip() for th in soup.select('thead th') if th.div.text.strip()]
print("表头:", headers)

# 提取表格的行数据
rows = soup.select('.el-table__body-wrapper tbody tr')

data = []
for row in rows:
    cols = row.select('td .cell')
    row_data = [col.text.strip() for col in cols]
    data.append(row_data)

# 输出表格数据
for row in data:
    print(row)
