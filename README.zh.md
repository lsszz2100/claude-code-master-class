[English](README.md) · [한국어](README.ko.md) · **中文** · [日本語](README.ja.md)

# Claude Code 大师课

免费的韩语课程，用一个静态 HTML 文件讲解从安装到上下文工程的开发流程。

[在线学习](https://claude-code-tutorial-ko.vercel.app) · [代码仓库](https://github.com/lsszz2100/claude-code-master-class)

## 课程概览

17 章课程、15 组测验（共 45 题）、互动练习、结业证书、全文搜索和章节书签。

| 功能 | 说明 |
|---|---|
| 课程 | 权限、模型、命令、项目指令、子代理、技能、钩子和 MCP |
| 测验 | 每组 3 题，答错后显示正确答案和解析 |
| 互动练习 | 模拟终端、扩展选择助手和模型费用计算器 |
| 结业证书 | 在浏览器中输入姓名并保存为 PNG |
| 全文搜索 | 按 Ctrl/⌘ + K 搜索标题和正文并跳转到相应段落 |
| 章节书签 | 点击 ☆ 收藏章节，可在目录中只显示收藏的章节。书签仅保存在浏览器中 |

## 构建与回归测试

需要 Python Markdown、Node.js、Playwright 和 Chromium。预渲染后，课程运行时无需外部请求。最后一条命令运行 33 项检查，包括书签保存与筛选。

```sh
python3 build_course.py && node tools/prerender.mjs
node tools/regress.mjs
```

## 浏览器本地存储

| 键 | 内容 |
|---|---|
| `cc-theme` | 明暗主题 |
| `cc_read` | 已读章节 |
| `cc_quiz` | 每道题所选的答案 |
| `cc_bookmarks` | 收藏的章节编号 |
| `cc_prefs` | 存储偏好 |

## 许可与声明

代码采用 [MIT](LICENSE)，课程正文采用 [CC BY-NC-ND 4.0](LICENSE-CONTENT.md)。

本课程为非官方学习资料，与 Anthropic PBC 无隶属关系，未获其赞助或认可。
