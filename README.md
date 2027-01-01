# 芷兰校园模型

[下载整校 GLB](https://raw.githubusercontent.com/ZhiLan-Hackers/zhilan-campus/main/campus.glb) · [构建与同步记录](https://github.com/ZhiLan-Hackers/zhilan-campus/actions/workflows/models.yml) · [主楼上游基准](model/upstream.sha)

常德芷兰实验学校的非官方三维模型。整校文件包含七层教学主楼、内院和 27 个外围地块。单位为米，Y 轴向上，+Z 指向南门。请使用支持 `EXT_mesh_gpu_instancing` 的 glTF 2.0 加载器。图像、材质和几何都在文件内。

## 选择模型

| 文件 | 用途 |
| --- | --- |
| [campus.glb](campus.glb) | 同一坐标系的整校装配，可直接导入 |
| [model/main/](model/main/) · [model/main.mjs](model/main.mjs) | 主楼、课室、阶梯教室、庭院、雕塑和植物的参数与材质 |
| [model/forms.sculta](model/forms.sculta) · [model/ao.bin](model/ao.bin) | 建筑构件、雕塑原型和雕塑顶点遮蔽数据 |
| [model/Campus.sculta](model/Campus.sculta) · [tools/campus/](tools/campus/) | 旧版测算底稿，以及当前立面、场地、宿舍接缝和楼梯的参数脚本 |
| [model/site.js](model/site.js) · [model/finishes.mjs](model/finishes.mjs) | 外围高程、通行净空、植被、窗玻璃和标牌 |

需要单栋模型时，在成功构建的 Actions 记录中下载 **zhilan-parts**。其中 `parts/main.glb` 是主楼、内院和校园绿化，其余独立地块与它共用原点。单独查看宿舍时，一号楼与 `annex-2` 叠放，二号楼与 `annex-1` 叠放。旧版东西配楼与新版内院重叠，只作备选，整校不加载。十张乒乓球台位于一号楼和乘云楼之间。

## 从参数重建

需要 Node.js 24、Python 3.10 以上版本、Git 和可显示中文的系统字体。可以克隆本仓库，也可以下载 GitHub 源码 ZIP，解压后在含有 `package.json` 的目录运行以下命令。模型输入已全部包含在仓库内。手动合并上游更新需要 Git 工作树。

```sh
npm ci --ignore-scripts
npm run check
```

- `build/campus.glb` 是重建的整校文件。`build/manifest.json` 记录地块、实例数、三角面数、检查结果和文件校验值。
- `build/source/` 含 29 份可编辑的 Sculta 地块源及布局。`build/parts/` 含独立 GLB、预览和原型检查记录。修改旧底稿时需同步核实构件编号与 `prepare.py` 中的版本校验。修改雕塑拓扑后运行 `node tools/bake.cjs` 更新遮蔽数据。
- 本地修改验收后运行 `npm run accept` 更新仓库根目录的整校文件，连同参数改动一起提交。不同系统的字体栅格化会影响贴图和文件哈希。

Sculta 0.4.6 对各实体原型执行严格检查，要求 `WT=ok`、`NM=0`、`B=0`。导出后检查独立地块三角面，再从整校 GLB 读回每个实例，核对变换和 25 条往返路线的地面与身体净空。最后用 Three.js 的独立加载器 `GLTFLoader` 解码内嵌贴图，逐区比对实例数和三角面数。装配仍有接触和交叠提示。部分地块的接触分析未穷举，详见各地块 JSON 的 `lint`。

## 上游同步

[Campus models](.github/workflows/models.yml) 在推送到主线和提交合并请求时重建验证。每 6 小时检查一次 [snq666/zhilan-campus](https://github.com/snq666/zhilan-campus) 的 `main`，也可以在 Actions 选择主线手动运行。

1. [提取规则](tools/upstream.py) 仅接受七个程序化建模文件中的指定片段、构件参数和遮蔽数据。网页、交互、服务端、部署流程、书封照片和上游编译产物不进入本仓库。仅有页面变化时不产生新提交。
2. [同步脚本](tools/sync.py) 从记录的上游基准、独立仓库当前内容与新版本做三方合并。宿舍、餐英厅、体育馆、球场等本地参数由本仓库维护。遇到历史分叉、冲突、缺失文件、提取边界变化或新增独立模型资产时停止，保留现有主线。可用 `python -X utf8 tools/sync.py --check` 只做预检。
3. 只读任务完成构建和检查后，独立写入任务核对 GLB 的 SHA-256，从同一基准重做提取并核对变更指纹。只提交模型源、版本记录和通过检查的 GLB。并发更新导致无法快进时停止，不强推。同步只写入本仓库。

## 来源与还原范围

主楼源自 [snq666/zhilan-campus](https://github.com/snq666/zhilan-campus/tree/6a11e4fd8bef74aef5ae870c8397d5680da3e790)，以本仓库原有 [80d4dcc](https://github.com/ZhiLan-Hackers/zhilan-campus/commit/80d4dccba1339ba8ea215889f03dfb35ff4cc3dc) 为起点。整校底稿取自 [ZhiLan-Hackers/zhilan-campus-old-one](https://github.com/ZhiLan-Hackers/zhilan-campus-old-one/tree/238d8fe77783f82cca142b380e0aa017eab41e6c/sports-dining/source)，整合本地模型修订 `686b9ef`。站牌按[常德公交 2025 年公告](https://www.cdsgjgs.com/xwzx/tp/content_529229)作局部示意。

静态 GLB 使用固定姿态、教室简化陈设和通用材质。参数源另保留细部教室、程序化表面和微型植被。原有面片在静态导出时按需加厚，雕塑按分段保形重建。宿舍首层门厅、翼楼、餐英厅二层、看台和部分植被位置按图像与既有几何推定，不能代替现场测绘。

作者与素材权利归各自权利人。[Three.js 许可](THREE-LICENSE) 仅适用于该库。上游未附整套模型的通用开源许可，公开访问不代表获得另行分发授权。
