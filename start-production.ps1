# 生产环境启动脚本（选项二：不用 Docker）
# 使用前请按需修改下面三个变量

$env:ENV = "production"
# 数据库路径：默认使用脚本所在目录的 blog.db（无需新建 D:\data）
$env:DATABASE_URL = Join-Path $PSScriptRoot "blog.db"
$env:ALLOWED_ORIGINS = "http://localhost:3000"   # 前端地址，多个用逗号分隔

Set-Location $PSScriptRoot
python main.py
