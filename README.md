# StarResonance-ProfileCustomizer

<img src="./xmp.png" width="50%">

星痕共鸣（Blue Protocol: Star Resonance / BPSR）名片/头像自定义修改工具  
Profile & Avatar Customization Tool for Blue Protocol: Star Resonance (BPSR)

[中文](#中文) | [English](#english) | [日本語](#日本語)

---

# 中文

## 简介

**麦麦子名片头像修改工具** 是一款用于修改《星痕共鸣》（Blue Protocol: Star Resonance / BPSR）游戏内名片和头像的 PC 桌面工具。  
通过替换本地游戏文件的方式，将你喜欢的图片设置为游戏中的名片或头像。

> ⚠ **本工具完全免费且源码公开（MITNC-1.0），请勿购买任何付费副本。修改本地文件可能导致封号风险，请自行决定是否使用。**

---

## 功能一览

- **自动检索** — 自动扫描游戏数据包（.pkg），搜索名片和头像相关的 Texture2D 资源
- **图片编辑** — 内置图片编辑器：选框裁剪、方向键微调、亮度/对比度/饱和度/色温调节、缩放、图片平移
- **游戏内色调对齐** — 写包前自动做反向色彩补偿（含 Bloom 反演），抵消游戏后处理导致的偏色、暗部抬亮与高光压缩
- **效果预览** — 离线预测写入游戏后的效果（三栏对比），不消耗拍照道具
- **预设管理** — 保存当前裁剪结果与调色参数，随时一键切换
- **一键替换** — 异步执行，进度条实时显示，不卡界面
- **交互式更换流程** — 自动调整游戏窗口分辨率，分步引导完成拍照
- **备份还原** — 修改前自动备份原始文件，异常时自动还原，退出程序自动还原
- **多服务器兼容** — 支持国服、台服、港澳服、日服、国际服
- **手动窗口捕获** — 自动检测失败时可手动点击游戏窗口捕获

---

## 详细使用教程

### 准备工作

1. 从 [Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases) 下载最新版本的可执行文件（.exe）
2. 双击运行 `麦麦子名片头像修改工具 1.1.0.exe`
3. 首次启动需阅读并同意**用户协议**
4. 同意后会弹出**使用教程**对话框，你可以随时点击主窗口的「教程」按钮再次查看

### 第一步：选择游戏目录

1. 点击主窗口顶部的 **「选择目录」** 按钮
2. 在弹出的文件选择对话框中，找到星痕共鸣的安装文件夹
3. 通常路径类似：`D:\WeGameApps\rail_apps\STAR RESONANSE(2001991)\`
4. 程序会自动识别数据包所在位置（`Star_Data/StreamingAssets/container` 目录）
5. 选择成功后，输入框会显示游戏路径

> **提示**：如果选择目录后提示找不到数据包，请手动确认游戏目录下存在 `Star_Data/StreamingAssets/container` 文件夹。

### 第二步：查找资源

1. 点击 **「扫描数据包」** 按钮，程序会扫描游戏目录下的所有 `.pkg` 文件
2. 扫描完成后，选择查找方式：
   - **快速查找**（推荐）：优先尝试上次使用的数据包路径，命中则跳过全量扫描，速度极快
   - **完整查找**：扫描所有数据包中的每个资源，耗时较长但更彻底
3. 点击 **「开始查找」** 按钮
4. 程序会在后台搜索名片和头像相关的 Texture2D 资源，进度条会实时显示进度
5. 查找完成后，表格中会列出找到的资源，并自动分配为名片和头像
6. 如果找到多个资源，你可以手动在表格中选择不同的资源进行替换

> **关于速度**：查找速度取决于 CPU、内存和磁盘性能。完整查找可能耗时较长，但游戏更新后仍可正常使用，且兼容所有服务器版本。

### 第三步：编辑图片

> **重要**：请务必先打开游戏并进入协会场景，再执行此步骤，否则后续操作会卡死。

1. 切换到 **「编辑图片」** 选项卡
2. 点击 **「选择名片」** 或 **「选择头像」** 按钮，选择你想要的图片文件（支持 PNG、JPG、BMP 等格式）
3. 在左侧预览区，你会看到加载的图片和一个**蓝色选框**
4. 编辑图片：
   - **调整裁剪范围**：在蓝色选框内部按住拖动可移动选框位置，配合滚轮或缩放滑块调整取景范围（选框尺寸按目标比例固定）
   - **微调选框位置**：在编辑页按方向键可 1 像素微调蓝色选框，Shift + 方向键移动 10 像素（焦点停在滑块上时同样生效）
   - **平移图片**：拖动选框**外部**的区域，可以平移图片，选框保持不动
   - **缩放**：使用滑块或鼠标滚轮，支持 1%~300% 缩放
   - **亮度**：拖动滑块调节（-100 ~ +100），点击 `[R]` 重置，点击 `[-]`/`[+]` 微调
   - **对比度**：同上
   - **饱和度**：控制颜色鲜艳程度，同上
   - **色温**：暖色（偏黄）/ 冷色（偏蓝）偏移，同上
5. 点击 **「复位图片」** 可重置图片位置和缩放
6. 点击 **「重置图片」** 可恢复所有调节参数到默认值
7. 点击预览框可弹出**大图预览窗口**（非模态，可同时操作编辑器并实时更新）
8. **「对齐游戏内色调」**（默认勾选）：写入前对图片做反向色彩补偿（含 Bloom 反演），抵消游戏内后处理造成的偏色、暗部抬亮与高光压缩；取消勾选则写入原图，便于对比
9. **「效果预览」**：离线查看写入游戏后的效果（处理后源图 / 写入贴图 / 预测结果三栏对比），可在弹窗内切换名片与头像、调节 Bloom 强度与高光上限，并可保存图片，不消耗拍照道具
10. **预设**：点击 **「保存为预设」** 保存当前裁剪结果与调色参数（只保存裁剪后的图，不保存原始大图）；在 **「预设」** 下拉框中选中后**立即载入**（也可点 **「载入预设」** 重新载入），**「删除预设」** 用于清理；展开列表时鼠标指向某个预设在右下角预览效果
11. 调整满意后，点击 **「确认裁剪」** 保存裁剪结果
12. 点击 **「下一步」** 进入更换操作

### 第四步：更换操作（名片）

> **重要**：请先将游戏从全屏切换为窗口化模式！

1. 切换到 **「更换操作」** 选项卡
2. 确保游戏已启动，且程序检测到游戏窗口（显示绿色"已连接"）
   - 如果未自动检测到，点击 **「手动捕获游戏窗口」**，然后点击游戏窗口
   - 如果手动捕获仍无效，请尝试**以管理员权限运行本程序**
3. 点击 **「开始更换名片」**
4. 按照程序提示逐步操作：

   **步骤 1**：进入协会，站在拍照点位 → 点击「下一步」
   
   **步骤 2**：选中"拍名片"后按 F 进入界面，选择「坐下」动作后点击暂停动作，在背景中选择要自定义的图片 → 点击「下一步」
   > 程序会自动调整窗口大小为细长条状
   
   **步骤 3**：回到游戏，将橙色摄像框**向上拖动到最顶端** → 点击「下一步」
   > 程序会进一步调整窗口分辨率
   
   **步骤 4**：**手动上下拖动一下橙色摄像框**（必须操作，否则名片会显示异常），然后按 Z 或 V 键拍照 → 点击「下一步」
   > ⚠ 这一步非常重要，不拖动摄像框会拍出灰色照片
   
   **步骤 5**：名片已更改完毕，点击「确认上传」完成流程
   > 程序会自动恢复窗口分辨率

### 第四步：更换操作（头像）

1. 切换到 **「更换操作」** 选项卡
2. 确保游戏窗口已连接
3. 点击 **「开始更换头像」**
4. 按照程序提示逐步操作：

   **步骤 1**：进入协会，站在拍照点位 → 点击「下一步」
   
   **步骤 2**：选中"拍头像"后按 F 进入界面，选择「坐下」动作后点击暂停动作，在背景中选择要自定义的图片 → 点击「下一步」
   > 程序会自动调整窗口大小
   
   **步骤 3**：拖动橙色摄像框到合适位置，按 Z 或 V 键拍照 → 点击「下一步」
   
   **步骤 4**：头像已更改完毕，点击「确认上传」完成流程

### 还原与备份

- 在更换过程中，程序会自动备份被修改的原始文件
- 任何步骤出现异常，程序会自动从备份还原已修改的文件
- 你也可以随时点击主窗口的 **「还原」** 按钮手动恢复原始文件
- **退出程序时也会自动还原备份**
- 用户数据（配置、备份、日志）保存在 `%LOCALAPPDATA%\SRProfileCustomizer`，裁剪缓存存放在 `%TEMP%\SRProfileCustomizer`

---

## 常见问题

<details>
<summary>点击展开</summary>

**Q. 为什么图片能选择的位置那么小？**  
A. 因为要适配星痕共鸣的名片大小（468×774 像素）。请选一张基础分辨率不要太大的图片进行替换。

**Q. 为什么查找的进度条这么慢？**  
A. 使用的是自搜索方法，优点是游戏更新也不影响使用，且兼容国际服、港澳台服等。缺点是依赖 CPU、内存、磁盘性能。

**Q. 为什么替换时窗口分辨率没有改变？**  
A. 请确保在开始前已将游戏从全屏切换为窗口化。如果仍然无效，请尝试以管理员权限运行本程序。

**Q. 为什么进度条卡在 45%？**  
A. 请不要替换文件之后再启动游戏或切换场景。请先进入协会场景，再进行文件替换。

**Q. 游戏出问题了！闪退/建模消失等异常现象？**  
A. 点击「还原」按钮可恢复原始文件。如果还原功能也失效，请在 WeGame 手动点击修复游戏。

**Q. 为什么替换出来的名片拍出来是灰色的？**  
A. 未在向上拖动完橙色摄像框后的下一步再次上下拖动摄像框，请严格按照提示操作第 4 步。

**Q. 国际服、港澳台服、日服可以使用吗？**  
A. 可以。程序已支持台服（StarTW.exe）、港澳服（StarHK.exe）、日服（StarJP.exe / BPSRJP.exe）、国际服（BPSR.exe）等进程名的自动检测。如果未检测到，可点击「手动捕获游戏窗口」手动选择。

**Q. 为什么应用修改时进度条不动然后闪退？**  
A. 1.0.4 版本已修复此问题（改为异步子线程执行 + 主线程轮询更新进度）。如仍遇到，请开启 Debug 模式后提交 Issue。

</details>

---

## Debug 模式

如需排查问题，可开启 debug 日志：

1. 点击主窗口顶栏的「设置」按钮
2. 在设置窗口中勾选「调试模式 (Debug)」
3. 点击「保存并重启」，程序将重新启动
4. 日志文件将自动生成在 `%LOCALAPPDATA%\SRProfileCustomizer\logs` 目录下
5. 排查完毕后建议回到设置窗口取消勾选

---

## 提交 Issue

遇到问题时，请按以下步骤操作：

1. 开启 Debug 模式（见上方说明）
2. 复现问题
3. 在 [Issues](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/issues) 页面提交
4. 附上 `%LOCALAPPDATA%\SRProfileCustomizer\logs` 下时间最近的日志文件，以便快速定位问题

---

## 从源码运行与构建

源码位于仓库的 `srcmain/` 目录，**不含更新检查、公告、使用统计等任何联网功能**。

**环境要求**：Python 3.8+、Windows（程序依赖 Win32 API 调整游戏窗口）

```bash
cd srcmain
pip install -r requirements.txt   # 依赖：PyQt5 / UnityPy / Pillow / psutil / numpy
python main.py                    # 启动
```

也可以直接双击 `srcmain/START CLIENT.CMD`，脚本会自动检查 Python 与依赖。

**打包为 exe**：

```bash
cd srcmain
pip install pyinstaller
pyinstaller build_spec.spec       # 产物在 srcmain/dist/ 下
```

---

## 更新日志

### 1.1.2

**客户端**
- 修复打包版写入数据包时提示失败（贴图写入失败）的问题：补全打包时遗漏的音频组件运行文件，并提前加载贴图写入模块，避免名片/头像写入阶段异常
- 常见问题新增失败原因与处理方法，以及回退到旧版本的方法

### 1.1.1

**客户端**
- 界面与交互优化：浅色主题、自定义标题栏、统一弹窗、设置页面重做、教程重写
- 预设改为选中后立即载入；导入新图片后会清除旧裁剪缓存
- 修复写包期间部分控件未锁定、手动分配数据包可重复、消息弹窗首帧透明等问题

### 1.1.0

**客户端**
- 配置、备份与日志迁移到用户目录 `%LOCALAPPDATA%\SRProfileCustomizer`，裁剪缓存放系统临时目录；旧版本数据会在首次启动时自动迁移，设置窗口中可一键打开该目录
- 重写数据包写入流程：保留原始压缩方式、原子替换并同步外部索引，写包后游戏内名片与头像的生效更可靠，同时避免数据包异常膨胀
- 大幅提升大尺寸图片（相机原图）的裁剪与调色响应速度
- 修复缩放窗口后裁剪选框位置漂移，以及重置调整后缩放状态不一致
- 修复搜索中途停止后不自动分配与跳转的问题
- 修复调整游戏窗口时偶发长时间无响应
- 其它稳定性优化

### 1.0.7

**客户端**
- 预览框与大图预览窗口新增蓝色虚线边框：深色/偏色图片也能看清裁剪边界（仅显示用，不会写入导出的图片）
- 新增预览彩蛋：未载入图片时点击预览框，弹出彩蛋图片与三语提示
- 最大化窗口布局优化：裁剪区、表格等工作区自适应放大，控制面板与按钮限宽不再拉伸变形，预览框随窗口适度变大
- 导入图片后预览框立即刷新，无需先拖动图片
- 新增非管理员权限启动提示
- 修复：程序目录只读时首次启动可能闪退的问题
- 修复：应用修改过程中关闭程序可能导致游戏文件损坏的问题（处理期间禁止退出）
- 修复：最大化状态下关闭程序后，下次启动窗口尺寸异常的问题
- 修复：异常退出残留的旧备份可能在游戏更新后覆盖新游戏文件的问题（备份新鲜度校验）
- 新增 WebP / GIF 图片格式导入支持

> 更早版本的更新记录见 [GitHub Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases)。

## 免责声明

本工具**完全免费且源码公开**（MITNC-1.0，见 [LICENSE](LICENSE)），请勿购买任何付费副本。  
原理为修改本地游戏文件，可能导致游戏损坏、数据异常，并存在**封号风险**。  
请自行决定是否使用，作者不对任何后果负责。

---

## 许可证

本项目以 **MIT + NO CLAUDE License（MITNC-1.0）** 发布，完整条款见 [LICENSE](LICENSE)。

你可以自由使用、修改和分发本程序；再分发时须保留原始版权与许可声明（含第 2 节排除条款）。Anthropic, PBC 及其关联方、Claude 等被排除方不在授权范围内。

---

## 作者

- 麦片 & GLM5.2
- GitHub: [OatmeaILL](https://github.com/OatmeaILL)
- 8 级活跃协会【瑝珑】，编号 40384

---

# English

## Introduction

**Maimai BPSR Profile & Avatar Customizer** is a PC desktop tool for modifying in-game profile cards (business cards) and avatars in **Blue Protocol: Star Resonance** (BPSR / 星痕共鸣).  
It replaces local game files to set your own images as in-game profile cards or avatars.

> ⚠ **This tool is completely free and source-available (MITNC-1.0). Please do not pay for it. Modifying local game files may result in account suspension. Use at your own risk.**

---

## Features

- **Auto-search** — Scans game data packages (.pkg) to find Texture2D resources for profile cards and avatars
- **Image Editor** — Built-in editor with crop selection, arrow-key nudging, brightness/contrast/saturation/color temperature adjustment, zoom, and pan
- **In-game Tone Matching** — Pre-compensates the image (including Bloom inversion) before writing, cancelling the game's post-processing color shift, shadow lift and highlight compression
- **Result Preview** — Predicts the in-game result offline in a three-column view, without consuming photo items
- **Presets** — Saves the current cropped result and color settings for one-click switching later
- **One-click Replace** — Async execution with real-time progress bar, no UI freezing
- **Interactive Workflow** — Automatically adjusts game window resolution, step-by-step photo-taking guidance
- **Backup & Restore** — Automatically backs up original files before modification; auto-restore on errors or program exit
- **Multi-server Support** — Compatible with CN, TW, HK, JP, and international servers
- **Manual Window Capture** — Manually select the game window if auto-detection fails

---

## Detailed Tutorial

### Preparation

1. Download the latest executable (.exe) from [Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases)
2. Double-click to run `麦麦子名片头像修改工具 1.1.0.exe`
3. On first launch, read and accept the **User Agreement**
4. A **Tutorial** dialog will appear automatically. You can also click the "Tutorial" button on the main window to view it again

### Step 1: Select Game Directory

1. Click the **"Select Directory"** button at the top of the main window
2. In the file dialog, locate the Blue Protocol: Star Resonance installation folder
3. Typical path: `...\Steam\steamapps\common\Star Resonance\` or your game launcher's install folder
4. The program will automatically detect the data package location (`Star_Data/StreamingAssets/container` folder)
5. Once successful, the game path will be displayed in the input field

> **Tip**: If the program cannot find the data package, manually verify that the `Star_Data/StreamingAssets/container` folder exists in your game directory.

### Step 2: Find Resources

1. Click **"Scan Packages"** to scan all `.pkg` files in the game directory
2. After scanning, choose a search mode:
   - **Quick Search** (recommended): Tries the previously used package path first; skips full scan if found
   - **Full Search**: Scans every resource in all packages; slower but more thorough
3. Click **"Start Search"**
4. The program searches for Texture2D resources related to profile cards and avatars in the background
5. When complete, the results are listed in a table, automatically assigned as card and avatar
6. If multiple resources are found, you can manually select different ones in the table

> **About Speed**: Search speed depends on CPU, memory, and disk performance. Full search may take longer, but it still works after game updates and is compatible with all server versions.

### Step 3: Edit Image

> **Important**: Make sure to launch the game and enter the guild (association) scene **before** this step, or the subsequent operations will freeze.

1. Switch to the **"Edit Image"** tab
2. Click **"Card"** or **"Avatar"** to choose your image file (supports PNG, JPG, BMP, etc.)
3. In the left preview area, you'll see the loaded image with a **blue selection box**
4. Edit the image:
   - **Adjust crop area**: Drag inside the blue selection box to move it, and use the mouse wheel or zoom slider to adjust framing (the box keeps the target aspect ratio)
   - **Nudge the box**: Arrow keys move the blue box by 1px, Shift + arrow keys by 10px (works even when a slider has focus)
   - **Pan image**: Drag the area **outside** the selection box to move the image (the selection box stays fixed)
   - **Zoom**: Use the slider or mouse wheel (1%~300%)
   - **Brightness**: Drag the slider (-100 ~ +100), click `[R]` to reset, click `[-]`/`[+]` for fine adjustment
   - **Contrast**: Same as above
   - **Saturation**: Controls color intensity, same as above
   - **Color Temperature**: Warm (yellowish) / Cool (bluish) shift, same as above
5. Click **"Reset Pos"** to reset image position and zoom
6. Click **"Reset Img"** to restore all adjustment parameters to defaults
7. Click the preview area to open a **large preview window** (non-modal, real-time updates while editing)
8. **"Match tone"** (checked by default): the image is pre-compensated (with Bloom inversion) before writing, cancelling the in-game post-processing color shift, shadow lift and highlight compression; uncheck to write the raw image for comparison
9. **"Preview"**: check the in-game result offline (processed source / written texture / predicted result in three columns); switch Card/Avatar, tune Bloom strength and highlight limit, and save images without consuming photo items
10. **Presets**: click **"Save preset"** to store the current cropped result and color settings (only the cropped image is stored); pick one in the **"Preset"** list to load it immediately (or click **"Load preset"** to reload), **"Delete preset"** removes one; hovering a preset in the open list previews it in the bottom-right thumbnail
11. When satisfied, click **"Confirm Crop"** to save
12. Click **"Next"** to proceed to the replacement workflow

### Step 4: Apply Changes (Profile Card)

> **Important**: Switch the game from fullscreen to windowed mode before starting!

1. Switch to the **"Apply Changes"** tab
2. Ensure the game is running and the program detects the game window (shows green "Connected")
   - If not detected, click **"Manually Capture Game Window"** and then click on the game window
   - If still not working, try running the program **as administrator**
3. Click **"Replace Profile Card"**
4. Follow the on-screen prompts step by step:

   **Step 1**: Enter the guild (association) and stand at the photo spot → Click "Next"
   
   **Step 2**: Select "Take Profile Card", press F to enter the interface, choose the "Sit" pose and pause it, then select the background image you want to customize → Click "Next"
   > The program will automatically resize the window to a tall, narrow shape
   
   **Step 3**: Go back to the game and **drag the orange camera frame all the way to the top** → Click "Next"
   > The program will further adjust the window resolution
   
   **Step 4**: **Manually drag the orange camera frame up and down a bit** (mandatory, otherwise the card will display incorrectly), then press the Z or V key to take a photo → Click "Next"
   > ⚠ This step is very important! Skipping it will result in a gray photo
   
   **Step 5**: The card has been changed. Click "Confirm Upload" to complete the process
   > The program will automatically restore the window resolution

### Step 4: Apply Changes (Avatar)

1. Switch to the **"Apply Changes"** tab
2. Ensure the game window is connected
3. Click **"Replace Avatar"**
4. Follow the on-screen prompts:

   **Step 1**: Enter the guild and stand at the photo spot → Click "Next"
   
   **Step 2**: Select "Take Avatar", press F to enter the interface, choose the "Sit" pose and pause it, then select the background image → Click "Next"
   > The program will automatically resize the window
   
   **Step 3**: Drag the orange camera frame to the desired position, press Z or V to take a photo → Click "Next"
   
   **Step 4**: The avatar has been changed. Click "Confirm Upload" to complete

### Restore & Backup

- The program automatically backs up original files during modification
- If any step fails, the program will automatically restore modified files from backup
- You can also click the **"Restore"** button on the main window at any time
- **Backups are automatically restored when the program exits**
- User data (config, backups, logs) is stored in `%LOCALAPPDATA%\SRProfileCustomizer`; the crop cache lives in `%TEMP%\SRProfileCustomizer`

---

## FAQ

<details>
<summary>Click to expand</summary>

**Q. Why is the image selection area so small?**  
A. It must fit the BPSR card size (468×774 pixels). Choose an image that is not too large in resolution.

**Q. Why is the search progress bar so slow?**  
A. The program uses a self-search method that works even after game updates and is compatible with all server versions. Speed depends on CPU, memory, and disk performance.

**Q. Why doesn't the window resolution change during replacement?**  
A. Make sure to switch the game from fullscreen to windowed mode before starting. If it still doesn't work, try running the program as administrator.

**Q. Why is the progress bar stuck at 45%?**  
A. Do not launch the game or switch scenes after replacing the files. Enter the guild scene first, then replace the files.

**Q. The game is broken! Crashes or missing models?**  
A. Click the "Restore" button to recover original files. If that doesn't work, manually repair the game through Steam or your game launcher.

**Q. Why is the card photo gray?**  
A. You did not drag the orange camera frame up and down in Step 4. Follow the on-screen instructions carefully.

**Q. Can I use this on international servers, Taiwan, Hong Kong/Macau, or Japan servers?**  
A. Yes. The program supports StarTW.exe (Taiwan), StarHK.exe (HK/Macau), StarJP.exe / BPSRJP.exe (Japan), and BPSR.exe (International). If not detected, use "Manually Capture Game Window".

**Q. Why does the progress bar freeze and the program crash during modification?**  
A. Version 1.0.4 fixed this issue (using async sub-thread execution + main thread polling). If it still occurs, enable Debug mode and submit an Issue.

</details>

---

## Debug Mode

To troubleshoot issues, enable debug logging:

1. Click the "Settings" button in the main window top bar
2. Check "Debug Mode" in the Settings window
3. Click "Save & Restart" to restart the program
4. Log files will be generated in `%LOCALAPPDATA%\SRProfileCustomizer\logs`
5. After troubleshooting, uncheck it in the Settings window

---

## Submitting Issues

1. Enable Debug mode (see above)
2. Reproduce the problem
3. Submit on the [Issues](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/issues) page
4. Attach the most recent log file from `%LOCALAPPDATA%\SRProfileCustomizer\logs`

---

## Run & Build from Source

The source code lives in `srcmain/` and contains **no update check, announcements, usage reporting or any other network feature**.

**Requirements**: Python 3.8+, Windows (the program uses Win32 APIs to resize the game window)

```bash
cd srcmain
pip install -r requirements.txt   # PyQt5 / UnityPy / Pillow / psutil / numpy
python main.py                    # run
```

You can also just double-click `srcmain/START CLIENT.CMD`, which checks Python and dependencies automatically.

**Build a standalone exe**:

```bash
cd srcmain
pip install pyinstaller
pyinstaller build_spec.spec       # output in srcmain/dist/
```

---

## Changelog

### 1.1.2

**Client**
- Fixed package writing failing with a texture write error in the packaged build: bundled the missing audio component runtime file and preloaded the texture writing module to avoid errors during profile card/avatar writing
- Added common failure causes, fixes, and rollback instructions to the FAQ

### 1.1.1

**Client**
- UI and interaction improvements: light theme, custom title bar, unified dialogs, redesigned settings page, rewritten tutorial
- Presets now load immediately when selected; importing a new image clears the old crop cache
- Fixed controls remaining active while writing packages, duplicate manual package assignment, and blank first paint of message dialogs

### 1.1.0

**Client**
- Configuration, backups and logs moved to `%LOCALAPPDATA%\SRProfileCustomizer`; the crop cache now lives in the system temp folder. Data from older versions is migrated automatically on first launch, and the settings window can open that folder directly
- Rewritten package writing: keeps the original compression, replaces files atomically and syncs the external index, so profile card and avatar changes take effect more reliably without inflating package size
- Much faster cropping and color adjustment for large images (camera originals)
- Fixed crop selection drifting after resizing the window, and inconsistent zoom state after resetting adjustments
- Fixed search results not being applied automatically after stopping a search midway
- Fixed occasional long freezes when resizing the game window
- Other stability improvements

### 1.0.7

**Client**
- Preview box and large preview window now draw a dashed blue border: dark or off-color images show their crop boundaries clearly (display only, never saved into exported images)
- New easter egg: clicking the preview box without a loaded image shows an easter egg picture with a trilingual hint
- Maximized window layout improvements: workspace areas (crop view, tables) expand while control panels and buttons stay width-capped; the preview box grows moderately with the window
- Preview thumbnail now refreshes immediately after importing an image
- New notice when the program is not running with administrator privileges
- Fixed a possible crash on first launch when the program folder is read-only
- Fixed possible game file corruption when closing the program while changes are being applied (exit is blocked during processing)
- Fixed abnormal window size on next launch after closing the program while maximized
- Fixed stale leftover backups possibly overwriting newer game files after a game update (backup freshness check)
- Added WebP / GIF image import support

> For older release notes, see [GitHub Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases).

## Disclaimer

This tool is **completely free** and **source-available under MITNC-1.0** (see [LICENSE](LICENSE)). Please do not pay for it.  
It works by modifying local game files, which may cause game corruption, data anomalies, and **account suspension risk**.  
Use at your own risk. The author assumes no responsibility for any consequences.

---

## License

This project is released under the **MIT + NO CLAUDE License (MITNC-1.0)**. See [LICENSE](LICENSE) for the full text.

You are free to use, modify and redistribute this program; redistributions must keep the original copyright and permission notices (including the Section 2 exclusion). Anthropic, PBC, its affiliates, and other Excluded Parties are granted no rights.

---

## Author

- OatmeaILL & GLM5.2
- GitHub: [OatmeaILL](https://github.com/OatmeaILL)
- Level 8 active guild【瑝珑】, ID: 40384

---

# 日本語

## 概要

**麦麦子 BPSR 名刺・アバター変更ツール** は、**星痕共鳴（Blue Protocol: Star Resonance / BPSR）** のゲーム内プロフィールカード（名刺）とアバターを変更するための PC デスクトップツールです。  
ローカルのゲームファイルを置き換えることで、好きな画像をゲーム内のプロフィールカードやアバターとして設定できます。

> ⚠ **このツールは完全無料のソース公開（MITNC-1.0）です。有料の副本を購入しないでください。ローカルファイルの変更によりアカウント停止のリスクがあります。自己責任でご使用ください。**

---

## 機能一覧

- **自動検索** — ゲームデータパッケージ（.pkg）をスキャンし、プロフィールカードとアバター用の Texture2D リソースを検索
- **画像エディター** — 内蔵エディター：切り抜き選択、方向キー微調整、明るさ/コントラスト/彩度/色温度調整、ズーム、画像移動
- **ゲーム内色味合わせ** — 書き込み前に逆補正（Bloom 反転を含む）を適用し、ゲーム内後処理による色ずれ・暗部の持ち上がり・ハイライト圧縮を打ち消します
- **プレビュー** — 書き込み後のゲーム内結果をオフラインで三欄予測表示（撮影アイテムを消費しません）
- **プリセット** — 現在の切り抜き結果と色設定を保存し、いつでもワンクリックで切り替え
- **ワンクリック置換** — 非同期実行、リアルタイム進行状況バー表示、UI のフリーズなし
- **対話型ワークフロー** — ゲームウィンドウの解像度を自動調整、段階的に写真撮影をガイド
- **バックアップ＆復元** — 変更前に自動バックアップ、エラー時や終了時に自動復元
- **マルチサーバー対応** — 中国サーバー、台湾、香港/澳門、日本、国際サーバーに対応
- **手動ウィンドウキャプチャ** — 自動検出に失敗した場合、ゲームウィンドウを手動で選択

---

## 詳細チュートリアル

### 準備

1. [Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases) から最新バージョンの実行ファイル（.exe）をダウンロード
2. ダブルクリックで `麦麦子名片头像修改工具 1.1.0.exe` を実行
3. 初回起動時に**利用規約**を読み、同意してください
4. 同意後、**チュートリアル**ダイアログが自動表示されます。メインウィンドウの「チュートリアル」ボタンからも再表示可能

### ステップ 1：ゲームディレクトリの選択

1. メインウィンドウ上部の **「ディレクトリを選択」** ボタンをクリック
2. ファイル選択ダイアログで、星痕共鳴のインストールフォルダを選択
3. 一般的なパス：`...\Steam\steamapps\common\Star Resonance\` またはゲームランチャーのインストールフォルダ
4. プログラムが自動的にデータパッケージの場所を検出します（`Star_Data/StreamingAssets/container` フォルダ）
5. 成功すると、入力フィールドにゲームパスが表示されます

> **ヒント**：データパッケージが見つからない場合は、ゲームディレクトリに `Star_Data/StreamingAssets/container` フォルダが存在するか確認してください。

### ステップ 2：リソースの検索

1. **「パッケージをスキャン」** をクリックし、ゲームディレクトリ内のすべての `.pkg` ファイルをスキャン
2. スキャン完了後、検索モードを選択：
   - **クイック検索**（推奨）：前回使用したパッケージパスを優先的に試行、見つかれば全スキャンをスキップ
   - **完全検索**：すべてのパッケージ内の全リソースをスキャン、時間はかかるがより徹底的
3. **「検索開始」** をクリック
4. バックグラウンドでプロフィールカードとアバターに関連する Texture2D リソースを検索
5. 完了すると、結果がテーブルに表示され、自動的にカードとアバターに割り当てられます
6. 複数のリソースが見つかった場合、テーブルから手動で選択できます

> **速度について**：検索速度は CPU、メモリ、ディスク性能に依存します。完全検索は時間がかかる場合がありますが、ゲームアップデート後も使用可能で、すべてのサーバーバージョンに対応しています。

### ステップ 3：画像の編集

> **重要**：このステップの前に、必ずゲームを起動してギルド（協会）シーンに入ってください。そうしないと後続の操作がフリーズします。

1. **「画像編集」** タブに切り替え
2. **「名刺」** または **「アバター」** をクリックし、画像ファイルを選択（PNG、JPG、BMP などに対応）
3. 左側のプレビューエリアに、読み込まれた画像と**青色の選択枠**が表示されます
4. 画像を編集：
   - **切り抜き範囲の調整**：青色の選択枠の内側をドラッグして位置を移動し、マウスホイールやズームスライダーで範囲を調整（枠はアスペクト比を維持）
   - **選択枠の微調整**：方向キーで 1 ピクセル、Shift + 方向キーで 10 ピクセル移動（スライダーにフォーカスがある場合も有効）
   - **画像の移動**：選択枠の**外側**をドラッグして画像を移動（選択枠は固定）
   - **ズーム**：スライダーまたはマウスホイール（1%~300%）
   - **明るさ**：スライダーをドラッグ（-100 ~ +100）、`[R]` でリセット、`[-]`/`[+]` で微調整
   - **コントラスト**：同上
   - **彩度**：色の鮮やかさを調整、同上
   - **色温度**：暖色（黄色寄り）/ 寒色（青寄り）にシフト、同上
5. **「位置を戻す」** で画像の位置とズームを初期状態に戻す
6. **「画像を戻す」** で色調整パラメータをデフォルトに戻す
7. プレビューエリアをクリックすると**拡大プレビューウィンドウ**を表示（非モーダル、編集と同時にリアルタイム更新）
8. **「色味補正」**（既定でオン）：書き込み前に逆補正（Bloom 反転を含む）を適用し、ゲーム内後処理による色ずれ・暗部の持ち上がり・ハイライト圧縮を打ち消します。オフにすると原図をそのまま書き込みます
9. **「プレビュー」**：書き込み後のゲーム内結果をオフライン確認（処理後の元画像 / 書き込みテクスチャ / 予測結果の三欄）。ウィンドウ内で名刺/アバターの切り替え、Bloom 強度とハイライト上限の調整、画像の保存が可能で、撮影アイテムを消費しません
10. **プリセット**：**「保存」** で現在の切り抜き結果と色設定を保存（切り抜き後の画像のみ、元の大容量ファイルは保存しません）。**「プリセット」** 一覧で選ぶと**すぐに読み込まれ**（**「読み込み」** で再読み込みも可能）、**「削除」** で不要なプリセットを削除。一覧を開いて項目にカーソルを合わせると右下にプレビューが表示されます
11. 満足したら **「切り抜き確定」** をクリックして保存
12. **「次へ」** をクリックして交換作業に進む

### ステップ 4：交換作業（プロフィールカード）

> **重要**：開始前にゲームをフルスクリーンからウィンドウモードに切り替えてください！

1. **「交換作業」** タブに切り替え
2. ゲームが起動しており、プログラムがゲームウィンドウを検出していることを確認（緑色の「接続済み」表示）
   - 検出されない場合、**「ゲームウィンドウを手動キャプチャ」** をクリックし、ゲームウィンドウをクリック
   - それでも無効な場合、**管理者として実行** してみてください
3. **「プロフィールカードを交換」** をクリック
4. 画面の指示に従って操作：

   **ステップ 1**：ギルド（協会）に入り、撮影スポットに立つ → 「次へ」をクリック
   
   **ステップ 2**：「プロフィールカード撮影」を選択し、F キーでインターフェースに入り、「座る」ポーズを選択して一時停止、カスタマイズしたい背景画像を選択 → 「次へ」をクリック
   > プログラムが自動的にウィンドウを細長い形状にリサイズ
   
   **ステップ 3**：ゲームに戻り、**オレンジ色の撮影フレームを一番上までドラッグ** → 「次へ」をクリック
   > プログラムがさらにウィンドウ解像度を調整
   
   **ステップ 4**：**オレンジ色の撮影フレームを上下に少しドラッグ**（必須。これを行わないとカードが正しく表示されません）、その後 Z または V キーで写真を撮影 → 「次へ」をクリック
   > ⚠ この手順は非常に重要です！スキップするとグレーの写真になります
   
   **ステップ 5**：カードの変更が完了しました。「アップロード確定」をクリックして完了
   > プログラムが自動的にウィンドウ解像度を復元

### ステップ 4：交換作業（アバター）

1. **「交換作業」** タブに切り替え
2. ゲームウィンドウが接続されていることを確認
3. **「アバターを交換」** をクリック
4. 画面の指示に従って操作：

   **ステップ 1**：ギルドに入り、撮影スポットに立つ → 「次へ」をクリック
   
   **ステップ 2**：「アバター撮影」を選択し、F キーでインターフェースに入り、「座る」ポーズを選択して一時停止、背景画像を選択 → 「次へ」をクリック
   > プログラムが自動的にウィンドウをリサイズ
   
   **ステップ 3**：オレンジ色の撮影フレームを適切な位置にドラッグし、Z または V キーで撮影 → 「次へ」をクリック
   
   **ステップ 4**：アバターの変更が完了しました。「アップロード確定」をクリックして完了

### 復元とバックアップ

- 交換処理中、プログラムは自動的に変更前のファイルをバックアップ
- エラーが発生した場合、自動的にバックアップからファイルを復元
- メインウィンドウの **「復元」** ボタンからいつでも手動復元可能
- **プログラム終了時にも自動的にバックアップを復元**
- ユーザーデータ（設定・バックアップ・ログ）は `%LOCALAPPDATA%\SRProfileCustomizer`、切り抜きキャッシュは `%TEMP%\SRProfileCustomizer` に保存されます

---

## よくある質問

<details>
<summary>クリックして展開</summary>

**Q. 画像の選択範囲がとても小さいのはなぜ？**  
A. 星痕共鳴のカードサイズ（468×774 ピクセル）に合わせる必要があるためです。解像度が大きすぎない画像を選んでください。

**Q. 検索の進行状況がとても遅いのはなぜ？**  
A. ゲームアップデート後も使用可能で、全サーバーバージョンに対応した自己検索方式を使用しています。速度は CPU、メモリ、ディスク性能に依存します。

**Q. 交換時にウィンドウ解像度が変わらないのはなぜ？**  
A. 開始前にゲームをフルスクリーンからウィンドウモードに切り替えてください。それでも無効な場合、管理者として実行してみてください。

**Q. 進行状況バーが 45% で止まるのはなぜ？**  
A. ファイルを置換した後にゲームを起動したりシーンを切り替えたりしないでください。先にギルドシーンに入ってからファイルを置換してください。

**Q. ゲームが壊れた！クラッシュやモデル消失が発生？**  
A. 「復元」ボタンをクリックして元のファイルを復元してください。復元が効かない場合は、Steam やゲームランチャーで手動修復を実行してください。

**Q. 交換したカード写真がグレーになるのはなぜ？**  
A. ステップ 4 でオレンジ色の撮影フレームを上下にドラッグしていません。画面の指示に従ってください。

**Q. 置換後に明るすぎる・色がおかしい・白背景が白飛びするのはなぜ？**  
A. ゲームは名刺とアバターに追加の後処理（Bloom、カラーグレーディング、ハイライト圧縮）を適用するため、原図をそのまま書き込むと見た目が変わります。現在は「色味補正」が既定でオンになっており、書き込み前に逆補正を行います。それでもずれる場合は「プレビュー」で予測結果を確認してから切り抜き直してください。

**Q. 国際サーバー、台湾、香港/澳門、日本サーバーでも使えますか？**  
A. はい。StarTW.exe（台湾）、StarHK.exe（香港/澳門）、StarJP.exe / BPSRJP.exe（日本）、BPSR.exe（国際）に対応しています。自動検出されない場合は「ゲームウィンドウを手動キャプチャ」をお試しください。

**Q. 修正中に進行状況バーが止まってプログラムがクラッシュするのはなぜ？**  
A. バージョン 1.0.4 でこの問題を修正しました（非同期サブスレッド実行 + メインスレッドポーリング）。まだ発生する場合は、デバッグモードを有効にして Issue を送信してください。

</details>

---

## デバッグモード

問題を調査するには、デバッグログを有効にします：

1. メインウィンドウ上部の「設定」ボタンをクリック
2. 設定ウィンドウで「デバッグモード」をチェック
3. 「保存して再起動」をクリックしてプログラムを再起動
4. ログファイルは `%LOCALAPPDATA%\SRProfileCustomizer\logs` に生成されます
5. 調査後は設定ウィンドウでチェックを外してください

---

## Issue の送信

1. デバッグモードを有効にする（上記参照）
2. 問題を再現する
3. [Issues](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/issues) ページで送信
4. `%LOCALAPPDATA%\SRProfileCustomizer\logs` の最新ログファイルを添付

---

## ソースからの実行とビルド

ソースコードは `srcmain/` にあり、更新確認・お知らせ・利用統計など**ネットワーク機能は一切含まれていません**。

**動作環境**：Python 3.8+、Windows（ゲームウィンドウのリサイズに Win32 API を使用）

```bash
cd srcmain
pip install -r requirements.txt   # PyQt5 / UnityPy / Pillow / psutil / numpy
python main.py                    # 起動
```

`srcmain/START CLIENT.CMD` をダブルクリックしても起動できます（Python と依存関係を自動チェック）。

**単体 exe のビルド**：

```bash
cd srcmain
pip install pyinstaller
pyinstaller build_spec.spec       # 出力先は srcmain/dist/
```

---

## 更新履歴

### 1.1.2

**クライアント**
- パッケージ版でデータパッケージの書き込みが「テクスチャ書き込み失敗」でエラーになる問題を修正：パッケージ時に漏れていたオーディオコンポーネントのランタイムファイルを追加し、テクスチャ書き込みモジュールを事前に読み込むようにしました
- よくある質問に失敗原因・対処法と旧バージョンへの戻し方を追加

### 1.1.1

**クライアント**
- UI と操作の改善：ライトテーマ、カスタムタイトルバー、統一ダイアログ、設定画面の刷新、チュートリアルの書き直し
- プリセットは選択すると即座に読み込まれるように変更；新しい画像をインポートすると古い切り抜きキャッシュを削除
- 修正：書き込み中に一部コントロールが操作可能な問題、手動データパッケージ割り当ての重複、メッセージダイアログの初回描画が透明になる問題

### 1.1.0

**クライアント**
- 設定・バックアップ・ログをユーザーディレクトリ `%LOCALAPPDATA%\SRProfileCustomizer` に移動し、切り抜きキャッシュはシステムの一時フォルダに保存するようにしました。旧バージョンのデータは初回起動時に自動移行され、設定ウィンドウからそのフォルダを直接開けます
- データパッケージ書き込み処理を刷新：元の圧縮方式を維持し、アトミック置換と外部インデックス同期を行うことで、プロフィールカードとアバターの反映がより確実になり、パッケージサイズの肥大化も防ぎます
- 大きな画像（カメラの原画）の切り抜きと色調整の応答速度を大幅に改善
- 修正：ウィンドウサイズ変更後に切り抜き範囲がずれる問題、および調整リセット後にズーム状態が一致しない問題
- 修正：検索を途中で停止した際に結果が自動的に適用されない問題
- 修正：ゲームウィンドウのリサイズ時にまれに長時間応答しなくなる問題
- その他の安定性向上

### 1.0.7

**クライアント**
- プレビュー枠と拡大プレビューウィンドウに青い破線ボーダーを追加：暗い色や被った色の画像でも切り抜き範囲を確認しやすくなりました（表示のみで、書き出し画像には含まれません）
- イースターエッグを追加：画像未選択の状態でプレビュー枠をクリックすると、彩蛋画像と三言語のヒントを表示
- 最大化レイアウトの改善：切り抜きビューなどの作業領域は拡大し、コントロールパネルやボタンは幅制限で引き伸ばされなくなりました。プレビュー枠もウィンドウに合わせて適度に拡大
- 画像インポート後、プレビューが即座に更新されるように
- 管理者権限で実行していない場合の注意表示を追加
- 修正：プログラムフォルダが読み取り専用の場合、初回起動時にクラッシュする可能性がある問題
- 修正：変更適用中にプログラムを終了するとゲームファイルが破損する可能性がある問題（適用中は終了をブロック）
- 修正：最大化状態で終了した後、次回起動時のウィンドウサイズが異常になる問題
- 修正：異常終了で残った古いバックアップが、ゲーム更新後に新しいゲームファイルを上書きする可能性がある問題（バックアップ新鮮度チェック）
- WebP / GIF 画像形式のインポートに対応

> それ以前の更新履歴は [GitHub Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases) をご覧ください。

## 免責事項

このツールは**完全無料**のソース公開（**MITNC-1.0**、[LICENSE](LICENSE) 参照）です。有料の副本を購入しないでください。  
ローカルゲームファイルを変更する原理により、ゲームの破損、データ異常、**アカウント停止のリスク**があります。  
**自己責任**でご使用ください。作者は一切の責任を負いません。

---

## ライセンス

本プロジェクトは **MIT + NO CLAUDE License（MITNC-1.0）** で公開されています。全文は [LICENSE](LICENSE) をご覧ください。

自由に使用・改変・再配布できますが、再配布時は元の著作権表示と許可表示（第 2 条の除外条項を含む）を保持する必要があります。Anthropic, PBC およびその関連会社、Claude などの除外対象者にはいかなる権利も付与されません。

---

## 作者

- OatmeaILL & GLM5.2
- GitHub: [OatmeaILL](https://github.com/OatmeaILL)
- レベル 8 アクティブギルド【瑝珑】、ID: 40384