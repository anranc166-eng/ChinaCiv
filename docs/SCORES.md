# 科技与文化积分

本地打开地图后，点顶栏「科技」或「文化」可查看积分构成和省份榜。省份榜覆盖大陆 31 个省级行政区，同分并列（例如 1、1、3）。城市榜列出前 20 个地图城市；省份和城市详情同时显示分数与构成。港澳台未使用这两套名录，不记为零或纳入排名。

## 科技

- [教育部 2026 年全国高等学校名单](https://www.moe.gov.cn/jyb_xxgk/s5743/s5744/A03/202606/t20260618_1441074.html)：截至 2026-06-17，使用办学层次为「本科」的 1,412 所普通高校（包含职业本科）。
- [985 工程](https://www.moe.gov.cn/srcsite/A22/s7065/200612/t20061206_128833.html)与 [211 工程](https://www.moe.gov.cn/srcsite/A22/s7065/200512/t20051223_82762.html)为历史名单。按学校标识码计一次，985 30 分；其余 211 10 分；普通本科 1 分。未列入普通高校底表的军校不计入。
- 按名录所在地归属，昆山计入苏州，河北工业大学计入天津，西藏民族大学计入咸阳；不另按校区拆分。新疆 6 所学校没有相应地级旗标，保留在省级总分。

## 文化

景区数据由 [Atlas of China](https://www.atlasofchina.com/data/) 提供并经本项目转换。源数据及本项目派生景区清单采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)（保留署名）。项目代码许可不变。4A 取其景区总表公开快照，5A 取其对照文旅部名录的专表；快照于 2026-12-03 获取，不宣称 4A 或 5A 名录收录完整、最新。积分反映样本内收录结果，不是官方文化排名。

- 4A 1 分、5A 10 分；同一景区按最高等级计。使用供应方 ID 和名称对照；黄河壶口瀑布在陕晋有两条不同文旅部记录，分别归属。
- 本项目 `wonders.json` 每个已定位奇观另加 10 分，包含项目原有的世界遗产、国家公园、入选景区和大学奇观。与景区重叠是额外加成。跨省奇观按已有地图定位计一次。
- 直辖市按直辖市旗标合计；福建土楼跨多个城市，仅计福建；青海湖按代表位置归海南州。没有可靠城市匹配但知道省份的记录仅计入省份，不归给相邻城市。城市没有记录时表示这份快照计分为 0，不等于现实中没有此类项目。

## 复算与更新

不联网即可执行 `python3 -m pipeline build score_points`，从版本化的 `pipeline/score_data/*.csv`、地图城市、省份和奇观生成 `web/data/scores.json`；不改 GDP 等原有数据。新数据导入后再复算。校验：`python3 -m unittest discover -s tests`。

重新导入可下载下列文件，再运行 `python3 -m pipeline.import_score_data <下载目录> pipeline/score_data/atlas_cities.csv`（只有读取旧版 XLS 的导入步骤需要 `xlrd==2.0.2`，构建和运行不需要）：

| 保存为 | 来源 |
| --- | --- |
| `schools.xls` | [教育部本科／专科原始附件](https://www.moe.gov.cn/jyb_xxgk/s5743/s5744/202606/W020260618307096078684.xls) |
| `985.html` | [教育部 985 名录](https://www.moe.gov.cn/srcsite/A22/s7065/200612/t20061206_128833.html) |
| `211.html` | [教育部 211 名录](https://www.moe.gov.cn/srcsite/A22/s7065/200512/t20051223_82762.html) |
| `sites.csv` | [Atlas of China 景区总表](https://www.atlasofchina.com/data/sites.csv) |
| `5a.csv` | [Atlas of China 5A 专表](https://www.atlasofchina.com/data/5a-scenic-areas.csv) |

更新名录时先确认版本、结果条目数、机构名单历史名称和景区城市匹配，按需更新冻结的校验和省市对照表。若出现未知地名，导入器会中止，不静默按零处理。
