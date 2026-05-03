"""
终端主题/颜色

使用ANSI转义码实现终端颜色和样式。
支持亮色和暗色两种主题。
"""

import os
import sys


class Theme:
    """终端颜色主题。

    使用ANSI转义码定义各种颜色和样式。
    """

    # ANSI重置码
    RESET = "\033[0m"

    # 样式码
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"

    def __init__(self, name: str = "dark"):
        """初始化主题。

        Args:
            name: 主题名称（dark/light）
        """
        self.name = name
        if name == "light":
            self._init_light()
        else:
            self._init_dark()

    def _init_dark(self) -> None:
        """初始化暗色主题。"""
        # 前景色
        self.primary = "\033[38;2;97;175;239m"       # 蓝色
        self.secondary = "\033[38;2;209;154;102m"     # 橙色
        self.success = "\033[38;2;152;195;121m"       # 绿色
        self.error = "\033[38;2;224;108;117m"         # 红色
        self.warning = "\033[38;2;229;192;123m"       # 黄色
        self.info = "\033[38;2;140;170;200m"          # 灰蓝
        self.text = "\033[38;2;188;190;194m"          # 浅灰
        self.text_bright = "\033[38;2;220;223;228m"   # 亮灰
        self.muted = "\033[38;2;120;124;130m"         # 暗灰

        # 代码高亮颜色
        self.code_keyword = "\033[38;2;198;120;221m"      # 紫色 - 关键字
        self.code_string = "\033[38;2;152;195;121m"       # 绿色 - 字符串
        self.code_comment = "\033[38;2;120;124;130m"      # 暗灰 - 注释
        self.code_number = "\033[38;2;209;154;102m"       # 橙色 - 数字
        self.code_function = "\033[38;2;97;175;239m"      # 蓝色 - 函数名
        self.code_builtin = "\033[38;2;224;108;117m"      # 红色 - 内置
        self.code_operator = "\033[38;2;188;190;194m"     # 浅灰 - 运算符
        self.code_decorator = "\033[38;2;229;192;123m"    # 黄色 - 装饰器
        self.code_class = "\033[38;2;229;192;123m"        # 黄色 - 类名

        # 背景色
        self.code_bg = "\033[48;2;40;44;52m"              # 代码块背景
        self.user_bg = "\033[48;2;40;44;52m"              # 用户消息背景
        self.tool_bg = "\033[48;2;30;34;42m"              # 工具输出背景

    def _init_light(self) -> None:
        """初始化亮色主题。"""
        self.primary = "\033[38;2;30;100;200m"
        self.secondary = "\033[38;2;200;120;50m"
        self.success = "\033[38;2;40;150,60m"
        self.error = "\033[38;2;200;50;50m"
        self.warning = "\033[38;2;180;140;30m"
        self.info = "\033[38;2;80;120;160m"
        self.text = "\033[38;2;50;50;50m"
        self.text_bright = "\033[38;2;30;30;30m"
        self.muted = "\033[38;2;140;140;140m"

        self.code_keyword = "\033[38;2;150;50;180m"
        self.code_string = "\033[38;2;40;130;60m"
        self.code_comment = "\033[38;2;140;140;140m"
        self.code_number = "\033[38;2;200;100;30m"
        self.code_function = "\033[38;2;30;100;200m"
        self.code_builtin = "\033[38;2;200;50;50m"
        self.code_operator = "\033[38;2;80;80;80m"
        self.code_decorator = "\033[38;2;160;120;30m"
        self.code_class = "\033[38;2;160;120;30m"

        self.code_bg = "\033[48;2;245;245;245m"
        self.user_bg = "\033[48;2;240;240;240m"
        self.tool_bg = "\033[48;2;235;235,235m"

    def style(self, text: str, *styles: str) -> str:
        """应用样式到文本。

        Args:
            text: 要样式化的文本
            *styles: 样式名称列表

        Returns:
            带有ANSI样式码的文本
        """
        prefix = "".join(styles)
        return f"{prefix}{text}{self.RESET}"

    def bold(self, text: str) -> str:
        """加粗文本。"""
        return self.style(text, self.BOLD)

    def dim(self, text: str) -> str:
        """变暗文本。"""
        return self.style(text, self.DIM)

    def colored(self, text: str, color: str) -> str:
        """着色文本。"""
        return self.style(text, color)

    @staticmethod
    def supports_color() -> bool:
        """检测终端是否支持颜色。"""
        # 如果设置了NO_COLOR环境变量，禁用颜色
        if os.environ.get("NO_COLOR"):
            return False
        # 检查是否是TTY
        if hasattr(sys.stdout, "isatty") and sys.stdout.isatty():
            return True
        # 检查常见的终端环境变量
        term = os.environ.get("TERM", "")
        if term in ("dumb", ""):
            return False
        return True


def get_theme(name: str = "dark") -> Theme:
    """获取主题实例。

    Args:
        name: 主题名称（dark/light/auto）

    Returns:
        Theme实例
    """
    if name == "auto":
        name = "dark"  # 默认使用暗色主题
    return Theme(name)
