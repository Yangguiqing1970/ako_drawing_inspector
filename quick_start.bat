@echo off
chcp 65001 >nul
echo.
echo ============================================================
echo    AKO Drawing Inspector v1.0 - 快速启动
echo    建筑图纸专业审查系统
echo ============================================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 检查依赖...
python -c "import openai, yaml, PIL" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装依赖包...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
    echo [成功] 依赖安装完成
) else (
    echo [成功] 依赖已安装
)

echo.
echo [2/3] 运行模块测试...
python test_quick.py
if errorlevel 1 (
    echo.
    echo [错误] 模块测试失败，请检查配置
    pause
    exit /b 1
)

echo.
echo [3/3] 准备就绪！
echo.
echo ============================================================
echo    可用命令示例：
echo ============================================================
echo.
echo    1. 单图审查：
echo       python cli.py inspect test_drawings\image.jpg --project 某项目 --type 平面
echo.
echo    2. 批量审查：
echo       python cli.py batch .\项目图纸\ --project 某项目
echo.
echo    3. 规范查询：
echo       python cli.py code "疏散距离"
echo.
echo    4. 查看帮助：
echo       python cli.py --help
echo.
echo ============================================================
echo.
echo 将您的图纸文件放入 test_drawings\ 目录后即可开始使用
echo.
pause
