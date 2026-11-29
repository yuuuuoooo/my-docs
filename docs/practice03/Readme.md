# 实践课3：Pi Agent 源码安装与编译

姓名：顾翎妤　　
学号：202430224034

## 1 实验准备：检查开发工具

在 PowerShell 中逐条执行三条检查命令，记录实际版本：

```powershell
node --version
npm --version
git --version
```

本机结果是 Node.js v24.9.0、npm 11.6.0、git version 2.56.1.windows.1。
![图 S1 环境依赖版本](images/S1.png)

## 2 获取源码与确认来源

确认源码确实落在本地，而不是只打开了网页：

```powershell
Get-Location
git remote -v
git branch --show-current
git rev-parse HEAD
git status --short
```
![图 S2 源码目录、远端、分支与提交编号](images/S2.png)

## 3 阅读配置，确认安装与编译的依据

在编辑器中打开仓库根目录，依次查看 README.md、package.json、package-lock.json、packages 目录以及 packages/coding-agent/package.json。README 的 Development 小节给出的开发命令依次是安装依赖、完整构建、离线重建、代码检查、测试和从源码运行。根 package.json 中声明了 engines 的最低 Node.js 版本，用 workspaces 把 packages 与 apps 下的多个子包纳入同一个依赖树，并通过 scripts 把常用操作固定成命令。package-lock.json 锁定依赖的具体版本与依赖关系。packages/coding-agent/package.json 则给出 CLI 包的 bin 入口与打包脚本。

![图 S3-1 根 package.json 中的 engines.node](images/S3-1.png)

![图 S3-2 根 package.json 中的 scripts.build](images/S3-2.png)

### 3.1 Node.js 版本要求写在哪里？
仓库根 package.json 的 engines.node 字段里，值为 >=22.19.0。这是项目自身的声明，不是 npm 的全局规则，npm 默认只把它当作安装时的告警依据，并不会硬性阻止安装，真正决定能否顺利构建的是这台机器上实际使用的 Node.js 版本。

### 3.2 npm run build 实际从哪里读取命令？
在根 package.json 的 scripts 对象里。npm 收到 npm run build 后取出 build 这个键对应的字符串，交给 shell 依次执行，而这条字符串本身只是 cd 进入各子包再调用子包自己的 npm run build。真正的编译动作发生在各子包 scripts.build 中，例如 coding-agent 包执行的是 build:unbundled 加上 node ../../scripts/build-coding-agent-bundle.mjs。因此 npm 并不对所有项目执行同一套编译流程，构建内容完全由项目配置决定。

## 4 安装项目依赖

确认当前目录包含根 package.json 后执行：

```powershell
npm install --ignore-scripts
```

这条命令完成四件事。它依据 package.json 与 package-lock.json 解析、下载并安装依赖，锁文件与声明一致时直接使用锁定版本。它在根目录建立 node_modules，并把 packages 下的本地包以 workspace 方式关联起来，因此子包之间互相引用时不需要各自再单独安装。它一并装入项目需要的库和开发工具，包括编译器与打包脚本。命令中的 --ignore-scripts 只是跳过安装阶段自动触发的生命周期脚本，例如 postinstall 与 prepare，它不影响之后主动执行 npm run build。

命令没有加 -g，安装的是当前项目的依赖，不会把本地修改过的 Pi 安装成全局 pi 命令，这一点在解读构建产物时很容易混淆。

![图 S4 依赖安装结束输出](images/S4.png)

本次安装结束时输出 changed 142 packages in 1m，随后提示 92 packages are looking for funding。输出中的三类信息需要分开看。Unknown project config 的两条警告指向仓库自己在 .npmrc 中声明的 min-release-age 与 min-release-age-exclude，本机 npm 11.6.0 尚未支持这两个字段，于是提示后直接忽略，本次安装并没有真正执行只安装发布满两天的包这一限制，属于配置兼容性提示而不是错误。deprecated prebuild-install@7.1.3 是依赖包不再维护的提示，由于使用了 --ignore-scripts，它的安装脚本根本没有执行，对本次结果没有影响。第三条 vulnerabilities 在本机没有出现，原因是依赖从 npmmirror 镜像获取，该镜像不提供审计接口，npm 于是静默跳过这一环节。因此这里不能写成 found 0 vulnerabilities，正确表述应当是本次未获得审计结果，不能据此认定依赖树没有已知漏洞，需要审计时应单独执行 npm audit。三类提示都没有导致命令失败。

## 5 本地编译与构建产物验证

仍在仓库根目录执行：

```powershell
npm run build
```

首次构建需要联网获取模型目录数据，这里的数据指模型目录与能力配置，不是下载大模型权重。本地客户端构建与模型推理服务是两件事。构建日志会依次进入 telemetry、schema、chord、tui、codemode、mcp、ai、durable、env、agent、coding-agent 这十一个子包，前一步成功才继续下一步，这正是根脚本中 && 的作用。观察这些日志可以看清调用关系，根构建脚本调用子包构建脚本，子包再调用编译器或生成脚本。

构建完成后检查并运行产物：

```powershell
Test-Path .\packages\coding-agent\dist\bundle\cli.js
node .\packages\coding-agent\dist\bundle\cli.js --version
```

![图 S5 构建结束输出、退出码、产物入口与版本号](images/S5.png)

本次构建最后输出 Built packages\coding-agent\dist\bundle (84 files, 9.4 MiB)，紧接着读取 $LASTEXITCODE 得到 0，Test-Path 返回 True，用本地路径运行产物得到版本号 1.5.2。四个证据同时成立才算这次构建真正完成，单个子包成功或只出现版本号都不足以证明整条根构建通过。

产物与源码的关系也需要记住。dist 保存构建结果，以后修改程序应当改 src 下的源码再重新构建，直接改 dist 中的文件会在下次构建时被覆盖。首次构建成功并且模型目录数据仍然有效后，后续可以改用 npm run build:offline，它仍会重新编译相关包，但复用已有模型数据，不能当作首次安装或首次数据初始化的替代命令。

## 6 启动本地源码版本并完成一次会话

先验证源码入口：

```powershell
.\pi-test.bat --version
```

![图 S6-1 源码入口版本验证](images/S6-1.png)

输出 1.5.2，与上一步构建产物版本一致。这个脚本名称里带 test，但它并不是执行整个测试套件，而是运行本地源码的入口。bat 文件把参数转交给同名 ps1，ps1 的核心是用 node --import 挂载 packages/coding-agent/src/experimental/source-resolver.ts 这个源码解析器，然后直接加载 packages/coding-agent/src/cli.ts。整个过程没有经过 dist，所以改 src 之后无需重新构建就能验证效果。

随后启动交互界面：

```powershell
.\pi-test.bat
```

![图 S6 本地源码启动的交互界面与模型回复](images/S6.png)

界面标题显示 pi-hunnu-2026，底部状态栏显示工作目录 D:\my-docs\pi-hunnu-2026 与 main 分支，可以确认这次对话来自本次克隆的仓库。发送的提示词是请用一句话说明源码和编译产物的区别，只回答问题，不修改文件。模型实际返回了中文回答，说明本地源码能够启动，并且能够完成一次真实的模型调用。这里要区分两件事，本地程序启动成功是一件事，模型调用是否成功取决于账户、网络与模型服务配置，两者不能混为一谈，也不能把模型调用失败当成编译失败。

### 6.1 如何确保运行的是本地源码？
依据有两点，一是从仓库根目录用相对路径调用仓库自带的启动脚本，而不是直接输入 pi，后者可能启动第一次实践课安装的全局版本，无法单独证明运行的是刚下载的源码，二是在 ps1 中实际被 Node 加载的是 src/cli.ts，而 dist/bundle/cli.js 完全没有参与。
### 6.2 源码入口与 dist/bundle/cli.js 入口分别适合什么场景？
源码入口适合开发调试，改完源码立即生效，还能直接对着 src 下断点或看报错行号。dist 入口适合验证构建是否成功，以及把产物分发给没有源码和构建环境的其他人。本次两者都验证了，并且版本号一致，说明源码与产物来自同一份提交。

## 7 困难与解决

本次实验遇到的第一个问题是旧环境卸载不彻底。先前通过官方安装包装过 Node.js，卸载后发现重新安装会提示已有更高版本并拒绝继续。排查后确认原因不在版本比较，而是注册表里仍留有 Node.js 的安装登记项，Windows Installer 因此认为高版本已经存在。同时系统 PATH 中还保留了一条指向已被清空目录的记录，命令仍能命中，于是 node -v 一直显示旧版本，看起来像是没卸干净。解决方式分两步，先清除残留的安装登记项与空目录，再从系统 PATH 中摘掉失效路径，然后改用 nvm-windows 统一管理版本，安装 24 系列并用 nvm use 切换，最后回读 node -v 与 where.exe node，确认命中的是版本管理器创建的符号链接而不是残留目录。

第二个问题是中文用户名带来的路径风险。本机用户目录为 C:\Users\顾翎妤，nvm 的安装根目录与工作目录一旦落在含中文的路径下，创建与切换版本链接时容易解析失败。规避办法是把 nvm 与项目全部放在英文路径，本项目实际位于 D:\my-docs\pi-hunnu-2026，构建过程没有再出现路径相关的报错。同理，npm 在中文目录下执行原生模块编译也容易出错，因此不在用户目录中运行安装与构建命令。

第三个问题是依赖安装后 package-lock.json 出现改动。这是 npm 版本差异与上述被忽略的配置共同造成的，锁文件属于小组共享文件，处理方式需要与组内统一，本次先保留改动并在报告中说明，没有擅自提交覆盖。

第四个问题是首次构建对网络的依赖。npm run build 需要联网刷新模型目录数据，网络不稳定时容易停在 ai 包这一步。处理方式是先确认镜像配置生效，再重试构建，不要中途中断进程。构建成功之后如果模型数据仍然有效，改用 npm run build:offline，把网络因素从后续构建中排除。

## 8 实验小结

用四句话概括本次建立的环境。源码在 D:\my-docs\pi-hunnu-2026，来自小组 fork 的仓库，当前提交为 c3cc91632d0a1950fb122605b190233f2aa0006e。依赖装在仓库根的 node_modules，并通过 workspaces 关联到 packages 下的各个子包，没有额外使用全局安装。构建由根 package.json 的 scripts.build 驱动，依次进入十一个子包执行各自的编译与打包，最终生成 84 个文件、约 9.4 MiB 的 dist/bundle。当前运行的是本地源码版本 1.5.2，启动方式为 .\pi-test.bat，它与构建产物 cli.js --version 的结果一致。
