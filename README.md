# 方堡工坊

用浏览器打开拼装台就能旋转和改搭「双塔门庭」。在「调整底板」分别选横向和纵向格数，再点「整板 3MF」，即可下载当前尺寸的庭院底板。预览、修改尺寸、保存和打包都可在本地离线完成。[打开在线拼装台](https://kevinfitzroy.github.io/castle-workshop/)

舞台实线标出拓竹 P2S 的 256 × 256 mm 打印面，虚线标出 240 × 240 mm 的整格建造范围。标准节距为 40 mm，层板实体宽 39.7 mm，供相邻层板并排。横纵分别支持 1–6 格，共 36 种矩形。底板居中，最大尺寸四边各余 8 mm。扩建保留已有格位。缩小时会显示受影响的格号，操作可以撤销。[拓竹 P2S 规格](https://blog.bambulab.com/the-icon-redefined-meet-the-p2s-a-completely-reengineered-version-of-the-ultra-productive-p1-series/)

选一面墙，点亮起的接口或拖到接口上。每面墙用一个中央扣固定墙脚。四壁齐备后可装层板或坡顶，带浅凹记号的一边扣紧，另外三边承托定位。拆盖时先轻掀记号边，再向上提。收口墙框先装，封顶后仍可从正面按入收口面板。[单格塔楼七件同盘](snap-kit/snap-tower-p2s.3mf) · [打印件目录](snap-kit/catalog.json)

默认「双塔门庭」为 3 × 2 格，共 22 件。打印包包含一体底板 3MF、所用标准件 STL、用量和库存 CSV、逐层装配说明以及包含底板尺寸的 design.json。更换底板尺寸会独立计算底板库存。旧 48 mm 作品可按原格号导入，使用这版几何重新输出。[整座城堡打印包](https://kevinfitzroy.github.io/castle-workshop/gatehouse-print.zip) · [120 × 80 mm 整板](https://kevinfitzroy.github.io/castle-workshop/snap-kit/B01-3x2.3mf) · [装配预览](previews/gatehouse.png)

「城门换岗」用了三种标准守卫。G01 持剑站在墙头，G02 持盾站在楼板，G03 骑马守在庭院。三款都能换到任一空闲的朝上卡点。整件直立打印，底座开孔朝下，捏住底座即可换岗。P2S 使用 PLA Basic、0.4 mm 喷嘴、0.20 mm 标准层高，三件同盘无支撑切片估算 32 分 19 秒、5.73 g。单款 STL 可从拼装台的打印清单下载。[守卫打印盘](snap-kit/guards-p2s.3mf) · [守卫合影](previews/guards.png) · [城门换岗装配图](previews/guard-watch.png)

P2S、PLA Basic、0.4 mm 喷嘴、0.20 mm 标准层高、无支撑，默认整板切片估算 27.50 g、56 分 37 秒。最大 240 × 240 mm 整板为 162.85 g、4 小时 49 分 27 秒。单格塔楼的七件同盘估算 34.15 g、1 小时 22 分 19 秒。默认、最大及长条底板均已验证为单一闭合实体。材料和耗时均为切片估算。

## 圆角矩形单柱扣试片

圆角矩形浅座限制小幅旋转，中央凸肩负责扣紧。一个孔片配两块柱片，只需打这一盘就能比较。上一版每侧凸肩为 0.10 mm，这一盘一道缺口为 0.16 mm，两道为 0.20 mm。先试一道，提起孔片轻摇，再捏住外露的一端掀开。换两道缺口的柱片，用同样动作比较。按原方向、100% 打印。X1C、PLA Basic、0.20 mm 层高、两道墙、无支撑估算 6.56 g、19 分 25 秒。[下载三件对比试片](joint-trials/snap-rect-fit.3mf) · [查看底座与凸肩](joint-trials/snap-rect-fit.png)

## 上一版椭圆单柱浅扣

试片中央只有一根短柱。根部的浅椭圆座限制转动，两侧的小凸肩扣进孔内。按 100% 同盘打印两件，压合后捏住试片长向外露的一端轻轻掀起。柱高 5.20 mm，孔深 7.00 mm。X1C、PLA Basic、0.20 mm 层高、两道墙、无支撑估算 4.72 g、15 分 39 秒。[下载单柱与孔片](joint-trials/snap-single-short.3mf) · [装配与剖面](joint-trials/snap-single-short.png)

## 上一版 6 mm 双柱试片

凸柱外形和配合孔按初版的 1.5 倍制作。柱身与窄口都为 6.00 mm，浅鼓头与孔腹都为 6.36 mm。中槽从 1.80 mm 收到 1.50 mm，占柱径的 25%。两件按 100% 同盘打印，X1C、PLA Basic、0.20 mm 层高、两道墙、无支撑估算 5.68 g、18 分 14 秒。[下载 6 mm 两件试片](joint-trials/snap-fit-6mm.3mf) · [横截面与装配剖面](joint-trials/snap-fit-6mm.png)

## 历史全楔块版

每面首层墙用一枚楔固定墙脚。每块层板或坡顶用四枚楔。叠第二层时，先抽出该边的楔，放入上层墙脚，再把原楔推回。收口墙框另配一块面板和两枚楔，从城墙外侧操作。默认双塔门庭共需 26 枚楔，带面板的完整单格共需 10 枚。

先打四件收口试片可体验薄端推紧、厚端反推的手感。全楔块单格盘使用小底座，并附一块供叠层试装的层板。这一代的默认作品使用固定六格底板。[四件收口试片](joint-trials/wedge-face-check.3mf) · [全楔块单格](joint-trials/wedge-castle-cell.3mf) · [装配图与试印说明](cad/wedge-kit-hld.md)


## 早期柱孔版的切片记录

早期原型采用一块 148 × 100 mm 的底板，划成六个格子，每格最多三层。以下用量取自当时的双柱版。

| 双塔门庭用件 | 数量 | X1C 切片用料 |
| --- | ---: | ---: |
| B01 庭院底板 | 1 | 44.55 g |
| W01 垛口城墙 | 9 | 49.96 g |
| W02 双窗城墙 | 7 | 38.28 g |
| W03 拱门城墙 | 2 | 9.13 g |
| F01 塔楼层板 | 1 | 7.76 g |
| R01 四坡塔顶 | 2 | 26.31 g |
| 合计 | 22 | 175.99 g |

六种模型和四个试片均通过单实体、水密网格、体积与落床方向检查。34 组 CAD 就位、邻接和插入位置检查均通过。将墙横向错开 1.2 mm 时，检查能检出碰撞。

Bambu Studio 2.7.0.55 按示例数量、同款同色各一盘生成了六盘 G-code。使用 X1 Carbon、0.4 mm 喷嘴、0.20 mm Standard、PLA Basic、15% 填充、两道壁、关闭支撑，总估时 6 小时 44 分。其他配置的耗时和用料会不同。

## 早期接口试片

先打印[四件配合试片](kit/fit-check.3mf)，同配置估算 5.95 g、19 分 55 秒。三条孔片用一至三道刻痕标明单边间隙，依次为 0.15、0.25 和 0.35 mm。当时的双柱件采用 0.25 mm。确认能轻松插到底并拔出后，用一格四墙和一块楼板试装，观察八根柱能否同时就位。儿童实际操作体验、反复拆装和磨损仍需实物验证。[接口尺寸与参数调整](cad/README.md)

穿销版的[五件试样](joint-trials/pinned-seat-quick.3mf)用止退钩固定墙脚与楼板。[装配图与完整单格](cad/pinned-seat-hld.md)

另有两组独立接口试件。[封顶收口墙](cad/closing-wall-hld.md)用后装的 T 形横闩验证最后一面墙的装配路径。[敞口墙槽](cad/open-seat-hld.md)用斜面承托普通墙，便于对比手感。

## 开发与发布

从仓库根目录使用 Node.js 22。构建后可直接用浏览器打开本地的 `index.html`。部署用的完整站点位于 `dist/`。

```sh
npm ci
npm run build
npm test
```

| 要修改的内容 | 源文件 |
| --- | --- |
| 页面布局、舞台、零件盒及对话框 | [HTML 模板](src/views/) |
| 按钮交互、库存和底板设置 | [交互组件](src/ui/) 与 [应用入口](src/app.mjs) |
| 三维显示与可用安装位置 | [场景](src/scene.mjs) 与 [拼装规则](src/rules.mjs) |
| 导入已有作品、读取本地存档 | [存档格式兼容](src/session.mjs) |
| 起始作品、打印清单与整板导出 | [示例](examples.json)、[打印包](src/print.mjs)、[底板](src/base-print.mjs) |
| 标准接口、建筑与守卫几何 | [CAD 源码及设计记录](cad/) |

推送到 `main` 会运行构建和测试，并上传网站构建产物。仓库在 Settings → Pages 启用 **GitHub Actions** 后，通过测试的主分支会自动上线。拉取请求会运行同样的构建与测试。也可以在 Actions 页面选中工作流，点击 **Run workflow** 手动发布。[GitHub Actions](https://github.com/kevinfitzroy/castle-workshop/actions/workflows/pages.yml)

网站构建使用仓库中的可打印模型。要修改几何，在 Python 3.12 虚拟环境中安装 CAD 依赖，然后核对模型。

```sh
python -m pip install -r cad/requirements.txt
python -m cad.snap_castle --check
```

修改 CAD 后，运行 `python -m cad.snap_castle` 重新生成标准件，再运行 `npm run build` 更新拼装台。零件缩略图与装配图取自实际 STL。[Blender 预览生成器](scripts/render_previews.py)
