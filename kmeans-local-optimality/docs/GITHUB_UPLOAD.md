# 把这个仓库上传到 GitHub（一步步）

本仓库已经在本地完成 git 提交，远程地址也已配置好
（`origin = https://github.com/X3Jake/kmeans-local-optimality.git`）。
你只需要做下面三步。

## 第 0 步：准备（只需一次）

1. 确认本机装了 git：命令行输入 `git --version`。
2. 准备一个 GitHub 账号（本仓库按用户名 `X3Jake` 配置）。
3. 生成一个 Personal Access Token（GitHub 已停用密码推送）：
   GitHub 网页 → 右上头像 → **Settings** → **Developer settings** →
   **Personal access tokens** → **Tokens (classic)** → **Generate new token**，
   勾选 `repo` 权限，生成后复制保存（只显示一次）。
   （或者安装 GitHub CLI：`winget install GitHub.cli`，然后 `gh auth login`，
   按提示在浏览器里授权，可跳过 token。）

## 第 1 步：在 GitHub 上建一个空仓库

打开 <https://github.com/new> ：

* Repository name：`kmeans-local-optimality`
* 选 **Public**（或 Private，随你）
* **不要**勾选 "Add a README"、".gitignore"、"license"（保持完全空，避免冲突）
* 点 **Create repository**

## 第 2 步：推送

```bash
cd "C:/Users/xlhzn/Desktop/Study/Information Geometry/Final/kmeans-local-optimality"
git push -u origin main
```

* 提示 Username 时输入 `X3Jake`；
* 提示 Password 时**粘贴 token**（不是账号密码）。
* 若装了 GitHub CLI，也可以一条命令代替第 1、2 步：
  `gh repo create kmeans-local-optimality --public --source=. --remote=origin --push`

推送成功后打开 `https://github.com/X3Jake/kmeans-local-optimality` 检查：
文件树、README、以及 **Actions** 标签页里 CI 是否变绿
（CI 会跑 `run_tests.py` → `run_demo.py` → `verify_report_numbers.py`）。

## 第 3 步：以后改了代码怎么更新

```bash
git add -A
git commit -m "说明这次改了什么"
git push
```

## 常见问题

* `remote origin already exists`：说明远程已配置，直接 push 即可；
  想换地址用 `git remote set-url origin <新地址>`。
* `failed to push ... fetch first`：你在网页上给仓库加过文件（README 等）。
  先 `git pull --rebase origin main` 再 push。
* 用户名不是 X3Jake：在项目根目录运行 `python setup_github.py 你的用户名`
  （会同步 README / pyproject / CITATION / 报告链接 / git remote），再重新提交推送。
* 报告里的代码链接在 `paper/main.tex` 的 "Code availability" 段，
  换用户名后记得重新编译：`pdflatex -output-directory=outputs main.tex`（跑两遍）。
