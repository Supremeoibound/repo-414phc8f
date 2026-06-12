# GitHub 账号管理器

一个用于批量管理 GitHub 账号的桌面工具，支持自动登录、自动修改密码和内置 2FA 验证功能。

## 功能特性

- **批量导入账号**: 支持 `账号----密码----2FA密钥` 格式的批量导入
- **自动登录**: 自动完成 GitHub 登录流程，支持 2FA 验证
- **自动修改密码**: 一键修改 GitHub 账号密码
- **2FA 验证码**: 内置 API 获取动态验证码，也支持本地 TOTP 生成
- **账号持久化**: 账号数据本地加密存储

## 安装

### 环境要求

- Python 3.8+
- pip

### 安装步骤

```bash
# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium
```

## 使用方法

### 启动程序

```bash
python main.py
```

### 导入账号

格式为每行一个账号：
```
邮箱----密码----16位2FA密钥
```

示例：
```
example@gmail.com----MyPassword----ABCDEFGHIJKLMNOP
```

### 2FA 验证码

支持两种方式获取验证码：

1. **内置 API**（默认）: 通过 `https://kloping.top/api/2fa0?secret={密钥}` 获取
2. **本地 TOTP**: 使用 pyotp 库在本地生成验证码

### 操作说明

1. 点击"批量导入"按钮导入账号
2. 选中账号后可以执行：
   - **登录选中**: 对选中的账号执行自动登录
   - **全部登录**: 对所有账号执行自动登录
   - **修改密码**: 修改选中账号的密码
   - **获取验证码**: 获取选中账号的 2FA 验证码
   - **删除选中**: 删除选中的账号

## 项目结构

```
github_manager/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── account.py          # 账号数据模型与管理
│   ├── two_factor.py       # 2FA 验证模块
│   └── github_automation.py # GitHub 自动化操作
├── ui/
│   ├── __init__.py
│   └── main_window.py     # 主窗口 UI
main.py                     # 程序入口
requirements.txt            # Python 依赖
```

## 技术栈

- **GUI**: PyQt5
- **浏览器自动化**: Playwright
- **2FA**: pyotp + 第三方 API
- **数据存储**: JSON 本地文件

## 注意事项

- 账号数据存储在 `~/.github_manager/accounts.json`
- 请确保网络环境可以正常访问 GitHub
- 建议在安全的网络环境下使用本工具
