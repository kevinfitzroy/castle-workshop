# 方堡工坊

给孩子设计一座可以拆开重搭的城堡。在浏览器里选庭院大小、搭塔楼、给守卫换岗，再把自己的设计导出成一块底板和一盒可重复使用的打印件。

**[打开在线 3D 拼装台](https://kevinfitzroy.github.io/castle-workshop/)** · [下载单格塔楼 3MF](https://kevinfitzroy.github.io/castle-workshop/snap-kit/snap-tower-p2s.3mf) · [下载接口试片 3MF](https://kevinfitzroy.github.io/castle-workshop/joint-trials/snap-rect-fit.3mf)

![双塔门庭的在线拼装界面。左侧是可旋转的城堡和庭院尺寸，右侧是可选零件，右上角是打印清单。](docs/images/workshop.png)

图中「双塔门庭」共 22 件，庭院是 3 × 2 格，实物为 120 × 80 mm。点「调整底板」选尺寸，从右侧选一个零件，再点模型上亮起的卡点。「打印清单」会算出每种零件的用量，并按已有库存列出要补打的件数。[下载这座城堡的完整打印包](https://kevinfitzroy.github.io/castle-workshop/gatehouse-print.zip)

## 标准接口

城墙脚和守卫底座各有一个盲孔，底板和墙头有对应的凸柱。向下按时，中间的槽让柱头两瓣向内收。最宽的凸肩越过孔喉后在孔腹回弹，提起零件时会有一道阻力。柱根做成圆角矩形，两端的直边限制转动，孔口中部的扩口给轻掀拆卸留出余量。

![标准单柱扣沿短边的真实 CAD 剖面。左侧标出柱高和中槽宽，右侧标出扣合时的盲孔深度、孔喉、孔腹和收尖的孔顶。](previews/snap-section.png)

下表是 **40 mm 城堡套件的名义 CAD 尺寸**。宽度沿柱根短边测量，高度和孔深都从两个零件贴合的平面起算。

| 部位 | 尺寸 | 配合方式 |
| --- | --- | --- |
| 圆角矩形柱根 | 长 8.80 × 宽 6.00 mm，四角 R1.00 mm | 根部直段高 0.60 mm，孔侧对应定位直边每边留 0.10 mm |
| 凸柱与中槽 | 柱高 5.20 mm，槽宽 1.50 mm | 槽底为 R0.75 mm 圆弧，下方保留 0.60 mm 实心柱根 |
| 孔喉与凸肩 | 孔喉宽 6.00 mm，凸头最宽 6.40 mm | 凸肩每侧凸出 0.20 mm，扣到底时落入宽 6.40 mm 的孔腹 |
| 盲孔与孔顶 | 孔深 7.00 mm，孔顶按 45° 收尖 | 孔口朝下打印时，最深处只需跨过 1.24 mm |

要做能扣进城堡的自定义零件，在底面中心减去 `cad.rect_snap.socket_tool()` 的孔型，把长边沿墙放置。例如守卫底座厚 8.35 mm，开孔后，孔顶上方还有 1.35 mm 实体。要加一个朝上的卡点，则在承托面合入 `cad.snap_castle.peg()`。两者的原点都在接合面。[接口轮廓与尺寸](cad/rect_snap.py) · [守卫底座的实际用法](cad/guards.py)

### 用自己的 PLA 试一下松紧

![接口试片的三件实物模型、柱根俯视和凸肩曲线。橙色柱片把手上的一道或两道 V 形缺口用于辨认档位。](joint-trials/snap-rect-fit.png)

一盘有两块柱片和一块共用孔片。把手边缘的 V 形缺口标明凸肩大小。**一道是每侧 0.16 mm，两道是每侧 0.20 mm。城堡采用实打选定的两道档。** 按原方向、100% 缩放打印，用同一块孔片轮流试两档。压到底后提起轻摇，再捏住外露的一端轻掀。用准备打城堡的线材和切片设置来试，手上的松紧最有参考价值。[下载三件对比试片](https://kevinfitzroy.github.io/castle-workshop/joint-trials/snap-rect-fit.3mf) · [历版试片与切片记录](docs/interface-history.md)

## 从一格底板搭到塔顶

![左图为 40 mm 底板俯视，四根凸柱沿四边放置，相对柱的中心距为 29 mm。右图是底板、四面墙和楼板的分解图，并标出北侧浅凹。](previews/cell-assembly.png)

1. **选底板。** 每格 40 × 40 mm，横纵各选 1–6 格，整片庭院输出成一个 3MF。拼装台的实线是拓竹 P2S 的 256 × 256 mm 打印面，虚线是最大 240 × 240 mm 的整格建造范围，四边各余 8 mm。[下载示例整板](https://kevinfitzroy.github.io/castle-workshop/snap-kit/B01-3x2.3mf)
2. **装墙或守卫。** 每个卡点离格中心 14.50 mm，相对两点的中心距为 29.00 mm。底座长边沿墙，对准中央凸柱向下按到贴平。墙头还可以再扣一名守卫。
3. **上楼或封顶。** 四面墙装齐后，把楼板或塔顶带浅凹记号的一边朝北。北侧一个标准锁孔扣紧，其余三个放宽的孔负责导向和承托。拆盖时从浅凹边轻掀再上提。楼板实体宽 39.70 mm，顶部四个卡点可继续搭下一层。拼装台上行号增大的方向为北，每格最多搭三层墙。
4. **装正面收口件。** W04 墙框先就位。W05 面板背面的单柱从城墙外侧水平压入，封顶后也能装。如果邻格会遮住墙框正面，先扣面板，再搭邻格。

## 让三名守卫换岗

![城门换岗装配图。从左到右是站在墙头的持剑守卫、扣在庭院底板上的骑马守卫、站在楼板上的持盾守卫。](previews/guard-watch.png)

持剑、持盾和骑马守卫各自一体打印，骑手和马也是一件。三款底座共用上面的盲孔，可以互换到任一外露的标准凸柱上。拆时捏住底座轻晃上提。在拼装台左上选择「城门换岗」就能改搭这组示例。[三款守卫近看](previews/guards.png) · [下载守卫三件同盘](https://kevinfitzroy.github.io/castle-workshop/snap-kit/guards-p2s.3mf)

## 打印文件

下表是 Bambu Studio 采用 **P2S、PLA Basic、0.4 mm 喷嘴、0.20 mm 标准层高、无支撑**的切片估算。保留原摆放方向，守卫的底孔朝下，W05 面板平放、背面的柱朝上。

| 打印盘 | 内容 | 耗材 | 耗时 |
| --- | --- | ---: | ---: |
| [单格塔楼](https://kevinfitzroy.github.io/castle-workshop/snap-kit/snap-tower-p2s.3mf) | 一格底板、四面墙、塔顶、收口面板，共 7 件 | 34.15 g | 1 小时 22 分 19 秒 |
| [守卫三件](https://kevinfitzroy.github.io/castle-workshop/snap-kit/guards-p2s.3mf) | 持剑、持盾、骑马各一件 | 5.73 g | 32 分 19 秒 |
| [双塔门庭底板](https://kevinfitzroy.github.io/castle-workshop/snap-kit/B01-3x2.3mf) | 120 × 80 mm 庭院，一件 | 27.50 g | 56 分 37 秒 |

在「打印清单」里可以单独下载 STL，也可以导出整座作品的 ZIP。包内含一体底板 3MF、所用标准件 STL、用量与库存表、逐层装配说明和 `design.json`。在「玩法 → 读入作品」选择这个 JSON，就能接着搭建。底板库存按长宽分别计算，最大 240 × 240 mm 整板的切片估算为 162.85 g、4 小时 49 分 27 秒。旧 48 mm 作品可按原格号导入并用当前几何重新导出。[零件目录](snap-kit/catalog.json)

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

修改 CAD 后，运行 `python -m cad.snap_castle` 重新生成标准件，再运行 `npm run build` 更新拼装台。零件缩略图与装配预览取自实际 STL。运行 `python -m cad.interface_figures` 可从当前 CAD 重新生成接口剖面与单格分解图。[Blender 预览生成器](scripts/render_previews.py)
