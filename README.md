# Tetris (Python / tkinter)

一个用 Python 自带库 `tkinter` 写的俄罗斯方块小程序。

## 运行

推荐使用虚拟环境 `venv`：

```bash
cd /Users/yunuoma/Documents/test
source venv/bin/activate
python tetris.py
```

如果你不使用虚拟环境，也可以直接运行（前提是你的环境里有 Python）：

```bash
python tetris.py
```

## 控制

- `←` / `→`：左右移动
- `↓`：加速下落（soft drop）
- `↑`：顺时针旋转
- `Z`：逆时针旋转（也支持小写 `z`）
- `Space`：硬降
- `P`：暂停/继续
- `R`：重新开始
- `Esc`：退出

## 说明

本项目不依赖第三方包（`tkinter` 通常随 Python 安装；如果你系统里没有 `tkinter`，需要先安装对应的 Python GUI 组件）。

