"""
<TinUI, a modern frame to render various widgets elements for tkinter in one control.>
    Copyright (C) <2021-present>  <smart-space>
基于GPLv3和额外的LPGLv3许可发布
"""

import math
import time
from tkinter import (
    Tk,
    Toplevel,
    Canvas,
    Entry,
    Text,
    Scrollbar,
    Frame,
    PhotoImage,
    StringVar,
    BOTH,
    X,
    Y,
    RIGHT,
    BOTTOM,
    Place,
    Grid,
    Pack,
)
from tkinter import ttk
from tkinter import font as tkfont
from webbrowser import open as webopen
from typing import Union
import collections
import sys
import os
import shutil
import uuid

try:
    from .TinUIXml import (
        TinUIXml,
        TinUIThemeBase,
    )
except ImportError:
    from TinUIXml import TinUIXml, TinUIThemeBase

"""全部组件都是绘制的，除了输入型组件无法使用tkinter画布完成对应效果"""
# ==========
"""开发信息
开发者：Smart-Space（Junming Zhang）
版权：版权所有(C) 2019（原型框架，TinGroup子项目）|2021（正式命名TinUI）- present Smart-Space（Junming Zhang）
开发者邮箱：smart-space@qq.com|tsan-zane@outlook.com
语言：Python
技术基础：tkinter（tcl/tk）
开源平台：pypi、GitHub、csdn
开源协议：GPLv3, LGPLv3
"""


class FuncList(list):  # 控件的函数列表类
    def __init__(self, num: int = 10):
        list.__init__(self)
        for _ in range(0, num + 1):
            self.append(None)


class TinUIString(str):  # TinUI字符串类
    def __init__(self, string: str = ""):
        str.__init__(self)
        self.text = string


class TinUINum(int):  # TinUI数字类
    def __init__(self, integer: Union[int, float] = 0):
        int.__init__(self)
        self.num = integer


class TinUITheme(TinUIThemeBase):
    """
    专门为特有样式的TinUI或BasicTinUI提供的类
    适用于重写样式配色的TinUI或BasicTinUI
    该类允许重写样式的TinUI或BasicTinUI使用TinUIXml
    """

    solid_background_fill_color_base = ''   # SolidBackgroundFillColorBase，例如 '#F3F3F3'（不透明基底）
    layer_fill_color_default = ''           # LayerFillColorDefault，例如 '#FFFFFF'
    control_fill_color_default = ''         # ControlFillColorDefault，例如 '#FFFFFF'（按钮常态）
    control_fill_color_secondary = ''       # ControlFillColorSecondary，例如 '#F9F9F9'（按钮 Hover）
    control_fill_color_tertiary = ''        # ControlFillColorTertiary，例如 '#F9F9F9'（按钮 Press）
    # 各令牌的透明度 α（以下为 Light 主题值）
    layer_fill_color_alpha = 0.5
    control_fill_color_default_alpha = 0.70
    control_fill_color_secondary_alpha = 0.50
    control_fill_color_tertiary_alpha = 0.33

    def __init__(self, ui, name="tinui-theme"):
        self.theme = name
        self.ui = ui
        self.bbox = ui.bbox
        self._panel_level = 1 # 当前所在面板层级
        self._layer_stack = [] # 层级上下文压栈，供 TinUIXml 面板模式在建树期间切换

    def change_theme_name(self, name: str):
        self.theme = name

    def get_theme(self):
        return self.theme

    @staticmethod
    def __parse_hex(hex_color):
        # 解析 #RGB/#RRGGBB 为 (r, g, b)
        value = str(hex_color).strip().lstrip('#')
        if len(value) == 3:
            value = ''.join(ch * 2 for ch in value)
        if len(value) < 6:
            raise ValueError(f'TinUITheme: 无法解析颜色 {hex_color!r}')
        try:
            return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
        except ValueError:
            raise ValueError(f'TinUITheme: 无法解析颜色 {hex_color!r}') from None

    def composite_color(self, bottom: str, fill: str, alpha: float) -> str:
        """合成色 = round((1 − α) × 底色 + α × 填充色)"""
        if not bottom or not fill:
            return ''
        br, bg_, bb = self.__parse_hex(bottom)
        fr, fg_, fb = self.__parse_hex(fill)
        a = min(max(float(alpha), 0.0), 1.0)

        def channel(b, f):
            return max(0, min(255, int(math.floor((1 - a) * b + a * f + 0.5))))

        return f'#{channel(br, fr):02x}{channel(bg_, fg_):02x}{channel(bb, fb):02x}'

    def layer_bg(self, level: int = 0) -> str:
        """第 level 层的层背景色"""
        level = int(level)
        if level < 0:
            raise ValueError('TinUITheme: level 不能为负数')
        base = str(self.solid_background_fill_color_base).strip()
        layer = str(self.layer_fill_color_default).strip()
        if not base or not layer:
            return ''
        color = base
        for _ in range(level):
            color = self.composite_color(color, layer, self.layer_fill_color_alpha)
        return color

    def control_colors(self, level: int = 1):
        """返回 (常态, Hover, Press) 按钮合成色"""
        try:
            level = int(level)
        except (TypeError, ValueError):
            raise ValueError(f'TinUITheme: level 必须是整数，收到 {level!r}') from None
        if level < 1:
            level = 1
        plane = self.layer_bg(level - 1)
        return (
            self.composite_color(plane, self.control_fill_color_default, self.control_fill_color_default_alpha),
            self.composite_color(plane, self.control_fill_color_secondary, self.control_fill_color_secondary_alpha),
            self.composite_color(plane, self.control_fill_color_tertiary, self.control_fill_color_tertiary_alpha),
        )

    def push_layer_context(self, level):
        """压入当前面板层级上下文"""
        level = int(level)
        if level < 1:
            level = 1
        self._layer_stack.append(getattr(self, '_panel_level', 1))
        self._panel_level = level

    def pop_layer_context(self):
        """弹出面板层级上下文"""
        if getattr(self, '_layer_stack', None):
            self._panel_level = self._layer_stack.pop()
        else:
            self._panel_level = 1

    def current_layer(self) -> int:
        """当前面板层级"""
        return getattr(self, '_panel_level', 1)

    def adjust_color_lightness(self, hex_color, factor):
        # 调整颜色亮度
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        if factor > 0:
            r = int(r + (255 - r) * factor)
            g = int(g + (255 - g) * factor)
            b = int(b + (255 - b) * factor)
        else:
            factor = -factor
            r = int(r * (1 - factor))
            g = int(g * (1 - factor))
            b = int(b * (1 - factor))
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        return f'#{r:02x}{g:02x}{b:02x}'


class TinUIFont:
    # 添加字体文件，见CustomTkinter

    linux_font_path = "~/.fonts/"
    darwin_font_path = "~/Library/Fonts/"

    @classmethod
    def init_font_manager(cls):
        # Linux
        if sys.platform.startswith("linux"):
            try:
                if not os.path.isdir(os.path.expanduser(cls.linux_font_path)):
                    os.mkdir(os.path.expanduser(cls.linux_font_path))
                return True
            except:
                return False

        # other platforms
        else:
            return True

    @classmethod
    def windows_load_font(
        cls,
        font_path: Union[str, bytes],
        private: bool = True,
        enumerable: bool = False,
    ) -> bool:
        """Function taken from: https://stackoverflow.com/questions/11993290/truly-custom-font-in-tkinter/30631309#30631309"""

        from ctypes import windll, byref, create_unicode_buffer, create_string_buffer

        FR_PRIVATE = 0x10
        FR_NOT_ENUM = 0x20

        if isinstance(font_path, bytes):
            path_buffer = create_string_buffer(font_path)
            add_font_resource_ex = windll.gdi32.AddFontResourceExA
        elif isinstance(font_path, str):
            path_buffer = create_unicode_buffer(font_path)
            add_font_resource_ex = windll.gdi32.AddFontResourceExW
        else:
            raise TypeError("font_path must be of type bytes or str")

        flags = (FR_PRIVATE if private else 0) | (FR_NOT_ENUM if not enumerable else 0)
        num_fonts_added = add_font_resource_ex(byref(path_buffer), flags, 0)
        return bool(min(num_fonts_added, 1))

    @classmethod
    def load_font(cls, font_path: str) -> bool:
        # Windows
        if sys.platform.startswith("win"):
            return cls.windows_load_font(font_path, private=True, enumerable=False)

        # Linux
        elif sys.platform.startswith("linux"):
            try:
                shutil.copy(font_path, os.path.expanduser(cls.linux_font_path))
                return True
            except:
                return False

        # MacOS
        elif sys.platform.startswith("darwin"):
            try:
                shutil.copy(font_path, os.path.expanduser(cls.darwin_font_path))
                return True
            except:
                return False

        # others
        else:
            return False


class BasicTinUI(Canvas):
    """基于tkinter的高级窗口绘制组件
    uid参数为每一个组件（除个别）的整体tag_name"""

    def __init__(self, master, **kw):
        if "highlightthickness" not in kw:
            kw["highlightthickness"] = 0
        Canvas.__init__(self, master, selectborderwidth=0, bd=0, **kw)
        self.init()
        self.bind("<Destroy>", self.__on_destroy, True)
        self.TINUIFONT = kw.get("font", "微软雅黑")
        self.TINUIFONTSIZE = kw.get("fontsize", 12)
        self.set_scale(kw.get("scale", 1.0))

    def init(self):
        self.images = []
        self._image_refs = {}
        self.title_size = {0: 20, 1: 18, 2: 16, 3: 14, 4: 12}
        self.windows = []  # 浮出控件的子窗口，需要开发者手动释放
        self.TINUISCALE = 1.0
        self.TINUI_RADIUS_SMALL = 9
        self.TINUI_RADIUS_LARGE = 17
    
    def set_scale(self, scale: Union[int, float] = 1.0):
        self.TINUISCALE = scale
        self.TINUI_RADIUS_LARGE = int(self.TINUISCALE * 17)
        if self.TINUI_RADIUS_LARGE%2 == 0:
            self.TINUI_RADIUS_LARGE += 1
        self.TINUI_RADIUS_SMALL = int(self.TINUISCALE * 9)
        if self.TINUI_RADIUS_SMALL%2 == 0:
            self.TINUI_RADIUS_SMALL += 1

    def scale_value(self, value: Union[int, float], needodd=False):
        """按缩放系数换算数值"""
        res = int(value * self.TINUISCALE)
        if needodd and res%2 == 0:
            res += 1
        return res
    
    def __get_font(self, delta=0):
        return f'{self.TINUIFONT} {self.TINUIFONTSIZE+delta}'

    def __get_text_size(self, text):
        # 获取文本元素字体大小
        font = self.itemcget(text, "font").split(" ")
        if len(font) == 1:
            return ""
        else:
            return " " + font[1]

    def __anchor_nw(bbox, pos):
        return pos[0] - bbox[0], pos[1] - bbox[1]

    def __anchor_n(bbox, pos):
        return pos[0] - (bbox[0] + bbox[2]) / 2, pos[1] - bbox[1]

    def __anchor_ne(bbox, pos):
        return pos[0] - bbox[2], pos[1] - bbox[1]

    def __anchor_e(bbox, pos):
        return pos[0] - bbox[2], pos[1] - (bbox[1] + bbox[3]) / 2

    def __anchor_se(bbox, pos):
        return pos[0] - bbox[2], pos[1] - bbox[3]

    def __anchor_s(bbox, pos):
        return pos[0] - (bbox[0] + bbox[2]) / 2, pos[1] - bbox[3]

    def __anchor_sw(bbox, pos):
        return pos[0] - bbox[0], pos[1] - bbox[3]

    def __anchor_w(bbox, pos):
        return pos[0] - bbox[0], pos[1] - (bbox[1] + bbox[3]) / 2

    def __anchor_center(bbox, pos):
        return pos[0] - (bbox[0] + bbox[2]) / 2, pos[1] - (bbox[1] + bbox[3]) / 2

    __anchor_dict = {
        "nw": __anchor_nw,
        "n": __anchor_n,
        "ne": __anchor_ne,
        "e": __anchor_e,
        "se": __anchor_se,
        "s": __anchor_s,
        "sw": __anchor_sw,
        "w": __anchor_w,
        "center": __anchor_center,
    }

    def __auto_anchor(self, uid, pos, anchor="nw"):  # 统一对齐方式
        bbox = self.bbox(uid)
        dx, dy = self.__anchor_dict[anchor](bbox, pos)
        self.move(uid, dx, dy)
        return dx, dy

    def __layout_nw(bbox, bboxuid):
        return bbox[0] - bboxuid[0], bbox[1] - bboxuid[1]

    def __layout_n(bbox, bboxuid):
        return (bbox[0] + bbox[2]) / 2 - (bboxuid[0] + bboxuid[2]) / 2, bbox[
            1
        ] - bboxuid[1]

    def __layout_ne(bbox, bboxuid):
        return bbox[2] - bboxuid[2], bbox[1] - bboxuid[1]

    def __layout_e(bbox, bboxuid):
        return bbox[2] - bboxuid[2], (bbox[1] + bbox[3]) / 2 - (
            bboxuid[1] + bboxuid[3]
        ) / 2

    def __layout_se(bbox, bboxuid):
        return bbox[2] - bboxuid[2], bbox[3] - bboxuid[3]

    def __layout_s(bbox, bboxuid):
        return (bbox[0] + bbox[2]) / 2 - (bboxuid[0] + bboxuid[2]) / 2, bbox[
            3
        ] - bboxuid[3]

    def __layout_sw(bbox, bboxuid):
        return bbox[0] - bboxuid[0], bbox[3] - bboxuid[3]

    def __layout_w(bbox, bboxuid):
        return bbox[0] - bboxuid[0], (bbox[1] + bbox[3]) / 2 - (
            bboxuid[1] + bboxuid[3]
        ) / 2

    def __layout_center(bbox, bboxuid):
        return (bbox[0] + bbox[2]) / 2 - (bboxuid[0] + bboxuid[2]) / 2, (
            bbox[1] + bbox[3]
        ) / 2 - (bboxuid[1] + bboxuid[3]) / 2

    __layout_dict = {
        "nw": __layout_nw,
        "n": __layout_n,
        "ne": __layout_ne,
        "e": __layout_e,
        "se": __layout_se,
        "s": __layout_s,
        "sw": __layout_sw,
        "w": __layout_w,
        "center": __layout_center,
    }

    def __auto_layout(self, uid, bbox, anchor="center"):
        bbox2 = self.bbox(uid)
        dx, dy = self.__layout_dict[anchor](bbox, bbox2)
        self.move(uid, dx, dy)
        return dx, dy

    def __ui_polygon(self, point2, fill="white", outline="black", width=1, tags=None):
        points = (
            *point2[0],
            point2[1][0],
            point2[0][1],
            *point2[1],
            point2[0][0],
            point2[1][1],
        )
        return self.create_polygon(
            points, fill=fill, outline=outline, width=width, tags=tags
        )

    def __tran_color(self, tran: str, border: str) -> str:
        if tran:
            return tran
        color = str(border).strip()
        if color.startswith("#") and len(color) == 7:
            try:
                r = int(color[1:3], 16)
                g = int(color[3:5], 16)
                b = int(color[5:7], 16)
            except ValueError:
                return "#01FF11"
        else:  # 颜色名等其它写法，交由tkinter解析
            try:
                r, g, b = (v >> 8 for v in self.winfo_rgb(color))
            except Exception:
                return "#01FF11"
        if b < 255:
            b += 1
        elif g < 255:
            g += 1
        elif r < 255:
            r += 1
        else:
            r -= 1
        return f"#{r:02x}{g:02x}{b:02x}"

    def __ui_toplevel(self, width, height, tran, focusout):
        if not tran:  # 未指定透明色时的兜底色
            tran = "#01FF11"
        top = Toplevel(self)
        top.withdraw()
        top.bind("<FocusOut>", focusout)
        top.protocol("WM_DELETE_WINDOW", top.destroy)
        self.windows.append(top)
        top.geometry(f"{width}x{height}")
        top.overrideredirect(True)
        top.title(f"{uuid.uuid1()}")
        top.attributes("-topmost", 1)
        if sys.platform.startswith("win"):
            top.attributes("-transparent", tran)
        elif sys.platform.startswith("darwin"):
            top.attributes("-transparentcolor", tran)
        else:
            tran = 'SystemWindow' # 其他平台不支持透明效果
        bar = BasicTinUI(top, bg=tran)
        bar.TINUIFONT = self.TINUIFONT
        bar.TINUIFONTSIZE = self.TINUIFONTSIZE
        bar.set_scale(self.TINUISCALE)
        bar.pack(fill="both", expand=True)
        def _on_destroy(event):
            if event.widget is not top:
                return
            try:
                top.unbind("<FocusOut>")
            except:
                pass
            try:
                if top in self.windows:
                    self.windows.remove(top)
            except:
                pass
        top.bind("<Destroy>", _on_destroy, True)
        return top, bar

    def __delete_uixml(self, uixml):
        # 删除伴随TinUIXml
        uixml.clean()

    def clean_windows(self):
        # 清除浮出控件子窗口
        for i in self.windows:
            try:
                i.destroy()
            except:
                continue
        self.images.clear()
        self._image_refs.clear()
        self.windows.clear()

    def __on_destroy(self, event):
        if event.widget is not self:
            return
        try:
            self.clean_windows()
        except:
            pass

    def delete(self, *items):
        if items:
            try:
                item_ids = set()
                for item in items:
                    item_ids.update(self.find_withtag(item))
                for item_id in item_ids:
                    image = self._image_refs.pop(item_id, None)
                    if image is not None:
                        try:
                            self.images.remove(image)
                        except ValueError:
                            pass
            except:
                pass
        return Canvas.delete(self, *items)

    def add_title(
        self,
        pos: tuple,
        text: str,
        fg="black",
        font="微软雅黑",
        size=1,
        anchor="nw",
        **kw,
    ):  # 绘制标题
        kw["anchor"] = anchor
        title = self.create_text(
            pos, text=text, fill=fg, font=(font, self.title_size[size]), **kw
        )
        uid = TinUIString(f"title-{title}")
        self.itemconfig(title, tags=uid)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return uid

    def add_paragraph(
        self,
        pos: tuple,
        text: str,
        fg="black",
        font=None,
        side="left",
        width=500,
        anchor="nw",
        **kw,
    ):  # 绘制段落
        font = font or self.__get_font()
        kw["anchor"] = anchor
        pgh = self.create_text(
            pos, text=text, fill=fg, font=font, justify=side, width=width, **kw
        )
        uid = TinUIString(f"paragraph-{pgh}")
        self.itemconfig(pgh, tags=uid)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return uid

    def add_button(
        self,
        pos: tuple,
        text: str,
        fg="#000000",
        bg="#CCCCCC",
        line="#CCCCCC",
        linew=3,
        activefg="black",
        activebg="#999999",
        activeline="#7a7a7a",
        onfg="black",
        onbg="#7a7a7a",
        online="#5a5a5a",
        font=None,
        minwidth=0,
        maxwidth=0,
        command=None,
        anchor="nw",
    ):  # 绘制按钮
        def in_button(_):
            nonlocal mouse_in
            mouse_in = True
            self.itemconfig(back, fill=activebg, outline=activeline)
            self.itemconfig(button, fill=activefg)

        def out_button(_=None):
            nonlocal mouse_in
            mouse_in = False
            self.itemconfig(back, fill=bg, outline=line)
            self.itemconfig(button, fill=fg)

        def on_click(_):
            self.itemconfig(back, fill=onbg, outline=online)
            self.itemconfig(button, fill=onfg)

        def out_click(event):
            if mouse_in:
                in_button(event)
            else:
                out_button(event)
            if command:
                command(event)

        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                self.__auto_layout(uid, (x1, y1, x2, y2), "center")
                self.coords(back, x1 + linew, y1 + linew, x2 - linew, y2 - linew)

        def change_command(new_func):
            nonlocal command
            command = new_func

        def disable(fg="#7a7a7a", bg="#cccccc"):
            self.itemconfig(button, state="disable", fill=fg)
            self.itemconfig(back, state="disable", disabledfill=bg)

        def active():
            self.itemconfig(button, state="normal")
            self.itemconfig(back, state="normal")
            out_button(None)
        font = font or self.__get_font()
        mouse_in = False  # 鼠标是否在按钮上
        button = self.create_text(pos, text=text, fill=fg, font=font, anchor="nw")
        uid = TinUIString(f"button-{button}")
        self.itemconfig(button, tags=uid)
        bbox = self.bbox(button)
        x1, y1, x2, y2 = bbox[0] - 3, bbox[1] - 3, bbox[2] + 3, bbox[3] + 3
        # 判断宽度的极限，分为最大化和最小化
        nowwidth = x2 - x1
        if 0 < maxwidth <= nowwidth:
            self.itemconfig(button, width=maxwidth)
            bbox = self.bbox(button)
            x1, y1, x2, y2 = bbox[0] - 3, bbox[1] - 3, bbox[2] + 3, bbox[3] + 3
            nowwidth = x2 - x1
        if nowwidth < minwidth:
            dx = minwidth - nowwidth
            x2 += dx / 2
            x1 -= dx / 2
        back = self.create_rectangle(
            (x1, y1, x2, y2), fill=bg, outline=line, width=self.scale_value(linew), tags=uid
        )
        self.tag_bind(uid, "<Button-1>", on_click)
        self.tag_bind(uid, "<ButtonRelease-1>", out_click)
        self.tag_bind(uid, "<Enter>", in_button)
        self.tag_bind(uid, "<Leave>", out_button)
        self.tkraise(button)
        self.__auto_anchor(uid, pos, anchor)
        funcs = FuncList(3)
        funcs.change_command = change_command
        funcs.disable = disable
        funcs.active = active
        uid.layout = __layout
        return button, back, funcs, uid

    def add_label(
        self,
        pos: tuple,
        text: str,
        fg="black",
        bg="#f0f0f0",
        outline="grey",
        font=None,
        anchor="nw",
    ):  # 绘制标签
        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                self.__auto_layout(uid, (x1, y1, x2, y2), "center")
                self.coords(back, x1 + 1, y1 + 1, x2 - 1, y2 - 1)
        font = font or self.__get_font()
        label = self.create_text(pos, text=text, fill=fg, font=font, anchor="nw")
        uid = TinUIString(f"label-{label}")
        self.itemconfig(label, tags=uid)
        bbox = self.bbox(label)
        x1, y1, x2, y2 = bbox[0] - 3, bbox[1] - 3, bbox[2] + 3, bbox[3] + 3
        back = self.create_rectangle(
            (x1, y1, x2, y2), fill=bg, outline=outline, tags=uid
        )
        self.tkraise(label)
        self.__auto_anchor(uid, pos, anchor)
        del bbox
        uid.layout = __layout
        return label, back, uid

    def add_checkbutton(
        self,
        pos: tuple,
        text: str,
        fontfg="black",
        fg="#868686",
        bg="#ededed",
        activefg="#868686",
        activebg="#e5e5e5",
        onfg="white",
        onbg="#334ac0",
        font=None,
        command=None,
        anchor="nw",
    ):  # 绘制复选框
        def button_in(_):
            if stateinfo:  # 已选中时保持提示色不变
                pass
            else:
                self.itemconfig(check, fill=activebg)
                self.itemconfig(outl, fill=activefg)

        def button_out(_):
            if stateinfo:
                pass
            else:
                self.itemconfig(check, fill=bg)
                self.itemconfig(outl, fill=fg)

        def go_func(_):
            nonlocal stateinfo
            if not stateinfo:
                self.itemconfig(check, fill=onfg)
                self.itemconfig(onsign, state="normal")
                stateinfo = True
            else:
                self.itemconfig(check, fill=bg)
                self.itemconfig(onsign, state="hidden")
                stateinfo = False
            if command != None:
                command(stateinfo)

        def flash():
            go_func(None)

        def on():
            nonlocal stateinfo
            stateinfo = False
            go_func(None)

        def off():
            nonlocal stateinfo
            stateinfo = True
            go_func(None)

        def disable(fg="#9B9B9B"):
            self.itemconfig(checkbutton, state="disable", fill=fg)
            self.itemconfig(checkname, state="disable")
            if not stateinfo:  # 因为上面设置了checkname三个子元素，标识符会自动显示
                self.itemconfig(onsign, state="hidden")

        def active():
            self.itemconfig(checkbutton, state="normal", fill=fontfg)
            self.itemconfig(checkname, state="normal")
            if not stateinfo:
                self.itemconfig(onsign, state="hidden")
        font = font or self.__get_font()
        stateinfo = False  # 是否勾选
        checkbutton = self.create_text(
            pos, text=text, fill=fontfg, font=font, anchor="nw"
        )
        uid = TinUIString(f"checkbutton-{checkbutton}")
        self.itemconfig(checkbutton, tags=uid)
        bbox = self.bbox(checkbutton)
        dic = bbox[3] - bbox[1]  # 位移长度
        midy = pos[1] + dic / 2  # 中间高度坐标
        midx = pos[0] + dic / 2  # 中间宽度坐标
        font_size = str(int(self.__get_text_size(checkbutton)) + 2)  # 字体大小
        self.move(checkbutton, dic + 5, 0)
        checkname = f"{uid}checkname"
        check = self.create_text(
            (midx, midy),
            text="\ue73b",
            anchor="center",
            font="{Segoe Fluent Icons} " + font_size,
            fill=bg,
            tags=(uid, checkname),
        )
        outl = self.create_text(
            (midx, midy),
            text="\ue739",
            anchor="center",
            font="{Segoe Fluent Icons} " + font_size,
            fill=fg,
            tags=(uid, checkname),
        )  # 外围边框
        onsign = self.create_text(
            (midx, midy),
            text="\ue73d",
            anchor="center",
            font="{Segoe Fluent Icons} " + font_size,
            fill=onbg,
            state="hidden",
            tags=(uid, checkname),
        )  # 选中标识符
        self.tkraise(onsign)
        self.tag_bind(uid, "<Enter>", button_in)
        self.tag_bind(uid, "<Leave>", button_out)
        self.tag_bind(uid, "<Button>", go_func)
        self.__auto_anchor(uid, pos, anchor)
        del bbox, dic, midy, midx, font_size
        funcs = FuncList(5)
        funcs.flash = funcs[0] = flash
        funcs.on = funcs[1] = on
        funcs.off = funcs[2] = off
        funcs.disable = funcs[3] = disable
        funcs.active = funcs[4] = active
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return checkbutton, check, funcs, uid

    def add_entry(
        self,
        pos: tuple,
        width: int,
        text: str = "",
        fg="#1b1b1b",
        bg="#fbfbfb",
        activefg="#1a1a1a",
        activebg="#f6f6f6",
        onfg="#000000",
        onbg="#ffffff",
        line="#e5e5e5",
        activeline="#e5e5e5",
        insert="#000000",
        font=None,
        outline="#868686",
        onoutline="#3041d8",
        icon="\ue974",
        anchor="nw",
        call="\uebe7",
        command=None,
    ):  # 绘制单行输入框
        # 这是一个半绘制组件
        def if_empty(event):
            nonlocal empty_flag
            ch = entry.get()
            if ch == "":
                empty_flag = True
                self.tag_unbind(funcw, "<Leave>")
                self.tag_unbind(funcw, "<Enter>")
                self.tag_unbind(funcw, "<Button-1>")
                self.itemconfig(funcw, text=icon, fill=fg)
            elif empty_flag:
                empty_flag = False
                self.itemconfig(funcw, text="\ue894")
                self.tag_bind(
                    funcw,
                    "<Enter>",
                    lambda _: self.itemconfig(funcw, fill=onoutline),
                )
                self.tag_bind(
                    funcw, "<Leave>", lambda _: self.itemconfig(funcw, fill=fg)
                )
                self.tag_bind(
                    funcw,
                    "<Button-1>",
                    lambda _: (entry.delete(0, "end"), if_empty(None)),
                )

        def call_command(event):
            text = entry.get()
            command(text)

        def focus_in(e):
            self.itemconfig(bottomline, fill=onoutline)
            backpos = self.coords(back)
            backpos[5] -= 1
            backpos[7] -= 1
            self.coords(back, *backpos)
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(outl, fill=activeline, outline=activeline)
            entry.config(background=onbg, foreground=onfg)

        def focus_out(e):
            self.itemconfig(bottomline, fill=outline)
            backpos = self.coords(back)
            backpos[5] += 1
            backpos[7] += 1
            self.coords(back, *backpos)
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(outl, fill=line, outline=line)
            entry.config(background=bg, foreground=fg)

        def mouse_enter(e):
            if entry.focus_get() == entry.nametowidget(entry):
                # 已获取焦点
                return
            self.itemconfig(back, fill=activebg, outline=activebg)
            entry.config(background=activebg, foreground=activefg)

        def mouse_leave(e):
            if entry.focus_get() == entry.nametowidget(entry):
                # 已获取焦点
                return
            self.itemconfig(back, fill=bg, outline=bg)
            entry.config(background=bg, foreground=fg)

        def __align(align_anchor):
            # 底部提示线等装饰元素在 tkinter 中的 bbox 会被整体放大（且基本只向下方多出一截），
            # 这里以可见外框 outl 的 bbox 为基准补正一次对齐偏移。
            ub = self.bbox(uid)
            vb = self.bbox(outl)
            if ub is None or vb is None:
                return
            ex, ey = self.__layout_dict[align_anchor](ub, vb)
            if ex or ey:
                self.move(uid, ex, ey)

        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                __align(anchor)
            else:
                self.itemconfig(funce, width=x2 - x1 - dwidth - self.scale_value(6))
                bbox1 = self.bbox(funce)
                coord = self.coords(outl)
                coord[0] = coord[6] = bbox1[0] + self.scale_value(1)
                coord[2] = coord[4] = bbox1[2] + dwidth - self.scale_value(1)
                self.coords(outl, coord)
                coord = self.coords(back)
                coord[0] = coord[6] = bbox1[0] + self.scale_value(2)
                coord[2] = coord[4] = bbox1[2] + dwidth - self.scale_value(2)
                self.coords(back, coord)
                coordl = self.coords(bottomline)
                coordl[0] = coord[0]
                coordl[2] = coord[2]
                self.coords(bottomline, coordl)
                self.__auto_anchor(
                    entrybutton, (bbox1[2], (bbox1[1] + bbox1[3]) / 2), "w"
                )
                self.__auto_layout(uid, (x1, y1, x2, y2), "center")
                __align("center")

        def entry_bind():
            entry.bind("<FocusIn>", focus_in)
            entry.bind("<FocusOut>", focus_out)
            entry.bind("<Enter>", mouse_enter)
            entry.bind("<Leave>", mouse_leave)

        # ---
        def get_entry():  # 获取文本
            return entry.get()

        def __delete():  # 删除文本
            entry.delete(0, "end")
            entry.focus_set()

        def __insert(index=0, text=""):  # 插入文本
            entry.insert(index, text)

        def __error(errorline="#c42b1c"):  # 错误样式
            self.itemconfig(bottomline, fill=errorline)

        def __normal():  # 正常样式
            entry["state"] = "normal"
            entry_bind()
            entry.focus_set()
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(bottomline, fill=onoutline)

        def __disable(fg="#9D9D9D", bg="#F5F5F5"):  # 禁用
            entry["state"] = "disable"
            entry.unbind("<FocusIn>")
            entry.unbind("<FocusOut>")
            entry.unbind("<Enter>")
            entry.unbind("<Leave>")
            entry.config(disabledbackground=bg, disabledforeground=fg)
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(bottomline, fill=outline)
        font = font or self.__get_font()
        empty_flag = True
        font = tkfont.Font(font=font)
        font_size = font.cget("size")
        var = StringVar()  # 变量
        trace_id = None
        entry = Entry(
            self,
            fg=fg,
            bg=bg,
            font=font,
            relief="flat",
            bd=0,
            highlightthickness=0,
            insertbackground=insert,
            textvariable=var,
            insertwidth=self.scale_value(1),
        )
        entry.var = var
        if text != "":
            empty_flag = False
            entry.insert(0, text)
        entry_bind()
        funce = self.create_window(
            pos, window=entry, width=width, anchor="nw"
        )  # 输入框画布对象
        # self.windows.append(entry)
        uid = TinUIString(f"entry-{funce}")
        entrybutton = f"entryb-{funce}"
        self.itemconfig(funce, tags=uid)
        bbox = self.bbox(funce)
        funcw = self.create_text(
            (bbox[0] + width, (bbox[1] + bbox[3]) / 2),
            text=icon,
            fill=fg,
            font=f"{{Segoe Fluent Icons}} {font_size}",
            anchor="w",
            tags=(uid, entrybutton),
        )
        bubbox = self.bbox(funcw)
        if command != None:  # 调用函数的绑定仅当存在command时启动
            button = self.create_text(
                (bubbox[2] + 2, (bbox[1] + bbox[3]) / 2),
                text=call,
                fill=fg,
                font=f"{{Segoe Fluent Icons}} {font_size}",
                anchor="w",
                tags=(uid, entrybutton),
            )
            self.tag_bind(
                button, "<Enter>", lambda _: self.itemconfig(button, fill=onoutline)
            )
            self.tag_bind(
                button, "<Leave>", lambda _: self.itemconfig(button, fill=fg)
            )
            self.tag_bind(button, "<Button-1>", call_command)
            entry.bind("<Return>", call_command)
            bubbox = self.bbox(button)
        bottomline = self.create_line(
            (bbox[0] + self.scale_value(2), bbox[3] - self.scale_value(1), bubbox[2] - self.scale_value(2), bbox[3] - self.scale_value(1)),
            fill=outline,
            width=self.TINUI_RADIUS_SMALL,
            capstyle="round",
            tags=uid,
        )  # bottomline
        back = self.__ui_polygon(
            ((bbox[0] + self.scale_value(2), bbox[1] + self.scale_value(2)), (bubbox[2] - self.scale_value(2), bbox[3] - self.scale_value(2))),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )  # back
        outl = self.__ui_polygon(
            ((bbox[0] + self.scale_value(1), bbox[1] + self.scale_value(1)), (bubbox[2] - self.scale_value(1), bbox[3] - self.scale_value(1))),
            fill=line,
            outline=line,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )  # outline
        self.lower(outl, bottomline)
        bbox1 = self.bbox(entrybutton)
        bbox2 = self.bbox(funce)
        dwidth = bbox1[2] - bbox2[2] + self.scale_value(6)
        del bbox1, bbox2, bubbox, bbox
        self.tkraise(entrybutton)
        self.__auto_anchor(uid, pos, anchor)
        __align(anchor)
        if_empty(None)
        trace_id = var.trace_add(
            "write", lambda name, index, mode, var=var: if_empty(None)
        )  # 变量绑定
        def __cleanup_entry(_):
            nonlocal trace_id
            try:
                if trace_id is not None:
                    var.trace_remove("write", trace_id)
            except:
                pass
            try:
                entry.unbind("<FocusIn>")
                entry.unbind("<FocusOut>")
                entry.unbind("<Enter>")
                entry.unbind("<Leave>")
                entry.unbind("<Return>")
            except:
                pass
        entry.bind("<Destroy>", __cleanup_entry, True)
        funcs = FuncList(7)
        funcs.get = get_entry
        funcs.insert = __insert
        funcs.delete = __delete
        funcs.error = __error
        funcs.normal = __normal
        funcs.active = __normal
        funcs.disable = __disable
        uid.layout = __layout
        return entry, funcs, uid

    def add_separate(
        self, pos: tuple, width: int, direction="x", fg="grey", anchor=None
    ):  # 绘制分割线
        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), "center")
            else:
                if direction == "x":
                    y = (y1 + y2) / 2
                    self.coords(separate, x1 + 1, y, x2 - 1, y)
                elif direction == "y":
                    x = (x1 + x2) / 2
                    self.coords(separate, x, y1 + 1, x, y2 - 1)

        bbox = list(pos)
        separate = self.create_line((*pos, *pos), fill=fg, width=3, capstyle="round")
        uid = TinUIString(f"separate-{separate}")
        self.itemconfig(separate, tags=uid)
        if direction == "x":
            bbox.append(pos[0] + width)
            bbox.append(pos[1])
        elif direction == "y":
            bbox.append(pos[0])
            bbox.append(pos[1] + width)
        self.coords(separate, bbox)
        del bbox
        uid.layout = __layout
        return uid

    def add_radiobutton(
        self,
        pos: tuple,
        width,
        text="",
        choices=("choose me",),
        fg="#1a1a1a",
        bg="#f2f2f2",
        font=None,
        activefg="#3c3c3c",
        activebg="#e9e9e9",
        command=None,
        anchor="nw",
    ):  # 绘制单选框
        def button_in(tag):
            self.itemconfig(tag, fill=activebg, outline=activebg)

        def button_out(t):
            for tag in back_list:
                self.itemconfig(tag, fill=bg, outline=bg)
            for t in choices_list:
                if t == None or t != now_choice:
                    self.itemconfig(t, fill=fg)

        def go_func(tag, _text, t):
            nonlocal now_choice
            now_choice = t
            for i in choices_back:  # 判断是否为当前选中
                if i not in back_list:
                    back_list.append(i)
                    button_out(t)
            back_list.remove(tag)
            self.itemconfig(tag, fill=activebg, outline=activebg)
            self.itemconfig(t, fill=activefg)
            if command != None:
                command(_text)

        def select(num):
            back = choices_back[num]
            _text = "select command"
            go_func(back, _text, choices_list[num])

        def disable():
            for f, b in zip(choices_list, choices_back):
                self.itemconfig(f, state="disable", fill="#7a7a7a")
                self.itemconfig(b, state="disable")

        def active():
            for f, b in zip(choices_list, choices_back):
                self.itemconfig(f, state="normal", fill=fg)
                self.itemconfig(b, state="normal")
        scale_4 = self.scale_value(4)
        font = font or self.__get_font()
        word = self.create_text(
            pos, text=text, fill=fg, font=font, anchor="nw", width=width
        )
        now_choice = None  # 当前选中项
        uid = TinUIString(f"radiobutton-{word}")
        self.itemconfig(word, tags=uid)
        start_x = pos[0]  # 起始x位置
        height = self.bbox(word)[3] + self.scale_value(3)  # 变量y位置
        choices_list = []
        choices_back = []
        for i in choices:
            choice = self.create_text(
                (start_x + self.scale_value(2), height + self.scale_value(2)),
                text=i,
                fill=fg,
                font=font,
                anchor="nw",
                width=width - scale_4,
                tags=uid,
            )
            bbox = self.bbox(choice)
            h = bbox[3] - bbox[1] + scale_4
            back = self.__ui_polygon(
                ((start_x + scale_4, height + scale_4), (start_x + width - scale_4, height + h - scale_4)),
                outline=bg,
                fill=bg,
                tags=uid,
                width=self.TINUI_RADIUS_SMALL,
            )
            self.tkraise(choice)
            height += h + scale_4
            choices_list.append(choice)
            choices_back.append(back)
            for item_id in (choice, back):
                self.tag_bind(
                    item_id,
                    "<Enter>",
                    lambda _, back=back: button_in(back),
                )
                self.tag_bind(
                    item_id,
                    "<Leave>",
                    lambda _, c=choice: button_out(c),
                )
                self.tag_bind(
                    item_id,
                    "<Button>",
                    lambda _, _text=i, back=back, c=choice: go_func(back, _text, c),
                )
        back_list = list(choices_back)
        self.__auto_anchor(uid, pos, anchor)
        del start_x, height, bbox, h
        funcs = FuncList(3)
        funcs.select = funcs[0] = select
        funcs.disable = funcs[1] = disable
        funcs.active = funcs[2] = active
        uid.layout = lambda x1, y1, x2, y2, _=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return word, choices_list, choices_back, funcs, uid

    def add_link(
        self,
        pos: tuple,
        text,
        url='',
        fg="#4f62ca",
        activefg="red",
        activebg="#eaeaea",
        font = None,
        anchor="nw",
        command=None,
    ):  # 绘制超链接
        def turn_red(event):
            self.itemconfig(link, fill=activefg)
            self.itemconfig(back, fill=activebg, outline=activebg)
            self["cursor"] = "hand2"

        def turn_back(event):
            self.itemconfig(link, fill=fg)
            self.itemconfig(back, fill="", outline="")
            self["cursor"] = "arrow"

        def go_url(event):
            # 先判断是否含有目标函数，有则只执行目标函数
            if command != None:
                command(url)
            else:
                # url如果是字符串，则打开网页；是方法，则执行函数
                if type(url) == str:
                    webopen(url)
                elif callable(url):
                    url(event)

        def disable(fg="#b0b0b0"):
            self.itemconfig(link, state="disable", fill=fg)
            self.itemconfig(back, state="disable")

        def active():
            self.itemconfig(link, state="normal", fill=fg)
            self.itemconfig(back, state="normal")
        font = font or self.__get_font()
        link = self.create_text(pos, text=text, fill=fg, font=font, anchor="nw")
        uid = TinUIString(f"link-{link}")
        self.itemconfig(link, tags=uid)
        font = self.itemcget(link, "font") + " underline"
        self.itemconfig(link, font=font)
        bbox = self.bbox(link)
        back = self.__ui_polygon(
            ((bbox[0] + 1, bbox[1] + 1), (bbox[2] - 1, bbox[3] - 1)),
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
            fill="",
            outline="",
        )
        self.tkraise(link)
        self.tag_bind(uid, "<Enter>", turn_red)
        self.tag_bind(uid, "<Leave>", turn_back)
        self.tag_bind(uid, "<Button-1>", go_url)
        if type(url) == str and url: # 为网址，显示提示框
            self.add_tooltip(
                uid, text=url, fg=fg, bg=self["background"], font=font, outline=activebg
            )
        self.__auto_anchor(uid, pos, anchor)
        del font, bbox
        funcs = FuncList(2)
        funcs.disable = funcs[0] = disable
        funcs.active = funcs[1] = active
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return link, back, funcs, uid

    def add_waitbar1(self,pos:tuple,fg='#0078D7',okcolor='#0f7b0f',r=20,anchor='nw'):#绘制圆形等待组件
        def __start(i):
            self.itemconfig(waitbar1,extent=i,start=90+i)
            self.update_idletasks()
            if i==355:
                start(0)
            else:
                start(i+5)
        def start(s=0):
            if is_ok:
                if progress == 100:
                    self.itemconfig(waitbar1,outline=okcolor)
                self.itemconfig(waitbar1,extent=360*progress//100+1,start=90)
                self.update_idletasks()
                return
            self.after(32,lambda :__start(s))
        def ok():
            nonlocal is_ok
            is_ok=True
        def go():
            nonlocal is_ok
            is_ok = False
            self.itemconfig(waitbar1, fill=fg)
            start()
        def set_progress(prog:int):
            nonlocal progress
            progress = prog
            if is_ok:
                start()
        def __layout(x1, y1, x2, y2, _):
            centerx = (x1+x2)//2
            centery = (y1+y2)//2
            self.coords(waitbar1, centerx-r, centery-r, centerx+r, centery+r)
        is_ok = True
        progress = 100 # 100/100
        bd = max(r//5, 1)
        bbox=(pos[0],pos[1],pos[0]+2*r,pos[1]+2*r)
        waitbar1=self.create_arc(bbox,outline=fg,extent=361,start=90,width=bd,style='arc')
        uid=TinUIString(f'waitbar1-{waitbar1}')
        self.itemconfig(waitbar1,tags=uid)
        
        self.__auto_anchor(uid,pos,anchor)
        funcs = FuncList(3)
        funcs.start = go
        funcs.stop = ok
        funcs.progress = set_progress

        uid.layout = __layout
        return waitbar1,funcs,uid

    def add_labelframe(
        self,
        widgets: tuple = (),
        title="",
        font=None,
        fg="#A8A8A8",
        bg="",
        pos=None,
        anchor=None,
    ):  # 绘制标题框
        font = font or self.__get_font(-2)
        sx, sy, ex, ey = self.bbox(widgets[0])  # 获取直接的起始位置
        for i in widgets:
            nsx, nsy, nex, ney = self.bbox(i)
            sx = nsx if nsx < sx else sx
            sy = nsy if nsy < sy else sy
            ex = nex if nex > ex else ex
            ey = ney if ney > ey else ey
        bg = self["background"] if bg == "" else bg
        back = self.__ui_polygon(
            ((sx + self.scale_value(3), sy - self.scale_value(9)), (ex - self.scale_value(3), ey - self.scale_value(3))), fill=bg, outline=bg, width=self.TINUI_RADIUS_LARGE
        )
        uid = f"labelframe-{back}"
        self.itemconfig(back, tags=uid)
        self.lower(back)
        outline = self.__ui_polygon(
            ((sx + self.scale_value(2), sy - self.scale_value(10)), (ex - self.scale_value(2), ey - self.scale_value(2))),
            fill=fg,
            outline=fg,
            width=self.TINUI_RADIUS_LARGE,
            tags=uid,
        )
        self.lower(outline)
        if title:
            label = self.create_text(
                ((sx + ex) // 2, sy - self.scale_value(20)),
                font=font,
                text=title,
                fill=fg,
                anchor="center",
                tags=uid,
            )
            lbbox = self.bbox(label)
            mask = self.create_line(
                (lbbox[0], sy - self.scale_value(10), lbbox[2], sy - self.scale_value(10)),
                fill=bg,
                width=self.TINUI_RADIUS_LARGE,
                capstyle="butt",
                tags=uid,
            )
            self.tag_raise(mask, back)
            self.tag_raise(label)
        else:
            label = None
        return label, back, outline, uid

    def add_combobox(
        self,
        pos: tuple,
        width: int = 200,
        height: int = 200,
        text="",
        content: tuple = (),
        fg="#1a1a1a",
        bg="#f8f8f8",
        outline="#c8c8c8",
        activefg="#1a1a1a",
        activebg="#f6f6f6",
        activeline="#cccccc",
        onfg="#5d5d5d",
        onbg="#f5f5f5",
        online="#e5e5e5",
        listfg="#1a1a1a",
        listactivefg="#191919",
        listactivebg="#e9e9e9",
        listonfg="#191919",
        listonbg="#ececec",
        listsel="#b4bbea",
        scrollbg="#f0f0f0",
        scrollcolor="#999999",
        scrollon="#89898b",
        tran="",
        font=None,
        anchor="nw",
        command=None,
    ):  # 绘制组合/下拉框
        def open_box(event):
            mouseout(None)
            self.move(button, 0, -1)
            if not drop:  # 未展开
                self.itemconfig(button, text="\ue70e")
                show(event)
            else:
                unshow(None)
                self.itemconfig(button, text="\ue70d")

        def move_box(event):
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(main, fill=onfg)
            self.itemconfig(button, fill=onfg)
            self.itemconfig(oline, fill=online, outline=online)
            self.move(button, 0, 1)

        def mousein(e):
            # 鼠标进入
            self.itemconfig(back, fill=activebg, outline=activebg)
            self.itemconfig(main, fill=activefg)
            self.itemconfig(button, fill=activefg)
            self.itemconfig(oline, fill=activeline, outline=activeline)

        def mouseout(e):
            # 鼠标离开
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(main, fill=fg)
            self.itemconfig(button, fill=fg)
            self.itemconfig(oline, fill=outline, outline=outline)

        def readyshow():  # 计算显示位置
            allpos = bar.bbox("all")
            # 菜单尺寸
            winw = allpos[2] - allpos[0] + 5
            winh = allpos[3] - allpos[1] + 5
            # 屏幕尺寸
            maxx = self.winfo_screenwidth()
            maxy = self.winfo_screenheight()
            wind.data = (maxx, maxy, winw, winh)

        def show(event):  # 显示的起始位置
            nonlocal drop
            drop = True
            # 初始位置
            maxx, maxy, winw, winh = wind.data
            bbox = self.bbox(uid)
            scx, scy = event.x_root, event.y_root  # 屏幕坐标
            dx, dy = (
                round(self.canvasx(event.x) - bbox[0]),
                round(self.canvasy(event.y) - bbox[3]),
            )  # 画布坐标差值
            sx, sy = scx - dx, scy - dy
            if sx + winw > maxx:
                x = sx - winw
            else:
                x = sx
            if sy + winh > maxy:
                y = sy - winh
            else:
                y = sy
            pickbox.geometry(f"{winw + 15}x{winh + 15}+{x - 4}+{y}")
            pickbox.attributes("-alpha", 0)
            pickbox.deiconify()
            it = 0
            for i in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1):
                pickbox.after(it * 20, lambda alpha=i: __show(alpha))
                it += 1

        def __show(alpha):
            pickbox.attributes("-alpha", alpha)
            pickbox.update_idletasks()
            if alpha == 1:
                pickbox.focus_set()

        def unshow(event):
            nonlocal drop
            drop = False
            pickbox.withdraw()
            self.itemconfig(button, text="\ue70d", fill=fg)

        def choose_this(word):
            self.itemconfig(main, text=word)
            unshow(None)
            if command:
                command(word)

        def select(num):
            self.itemconfig(button, text="\ue70e", fill=activefg)
            choose_this(content[num])

        def disable(fg="#9d9d9d", bg="#f5f5f5"):
            self.itemconfig(button, text="\ue70d", fill=fg)
            self.itemconfig(main, fill=fg)
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(uid, state="disabled")
            unshow(None)

        def active():
            self.itemconfig(button, fill=fg)
            self.itemconfig(main, fill=fg)
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(uid, state="normal")
        font = font or self.__get_font()
        if activefg == "":
            activefg = self["background"]
        main = self.create_text(pos, text=text, font=font, fill=fg, anchor="nw")
        uid = TinUIString(f"combobox-{main}")
        self.itemconfig(main, tags=uid)
        bbox = self.bbox(main)  # 文本尺寸
        x1, y1, x2, y2 = bbox[0] + 3, bbox[1] + 3, bbox[0] + width - 3, bbox[3] - 3
        drop = False  # 未展开
        iconfont = tkfont.Font(font=font)
        font_size = str(iconfont.cget("size"))
        button = self.create_text(
            (x2 - 1, (y1 + y2) / 2),
            text="\ue70d",
            fill=fg,
            font="{Segoe Fluent Icons} " + font_size,
            tags=uid,
            anchor="w",
        )  # 按钮
        x1, y1, x2, y2 = self.bbox(uid)  # 文本与按钮区域
        back = self.__ui_polygon(
            ((x1 + 1, y1 + 1), (x2 - 1, y2 - 1)), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid
        )
        oline = self.__ui_polygon(
            ((x1, y1), (x2, y2)), fill=outline, outline=outline, width=self.TINUI_RADIUS_SMALL, tags=uid
        )
        self.tkraise(back)
        self.tkraise(main)
        self.tkraise(button)
        self.tag_bind(uid, "<Button-1>", move_box)
        self.tag_bind(uid, "<ButtonRelease-1>", open_box)
        self.tag_bind(uid, "<Enter>", mousein)
        self.tag_bind(uid, "<Leave>", mouseout)
        wind = TinUINum()  # 记录数据
        pickbox, bar = self.__ui_toplevel(
            width + 16, height, self.__tran_color(tran, outline), unshow
        )
        bar.__ui_polygon(
            ((13, 13), (x2 - x1 - 4, height - 12)), fill=bg, outline=bg, width=17
        )
        bar.lower(
            bar.__ui_polygon(
                ((12, 12), (x2 - x1 - 3, height - 11)),
                fill=outline,
                outline=outline,
                width=17,
            )
        )
        boxback = bar.add_listbox(
            (2, 2),
            x2 - x1 - self.scale_value(7),
            height - self.scale_value(15),
            bg=bg,
            fg=listfg,
            data=content,
            activefg=listactivefg,
            activebg=listactivebg,
            onfg=listonfg,
            onbg=listonbg,
            sel=listsel,
            font=font,
            scrollbg=scrollbg,
            scrollcolor=scrollcolor,
            scrollon=scrollon,
            command=choose_this,
        )[1]
        bar.delete(boxback)
        self.__auto_anchor(uid, pos, anchor)
        readyshow()
        del iconfont, font_size, bbox, x1, y1, x2, y2
        funcs = FuncList(3)
        funcs.select = funcs[0] = select
        funcs.disable = funcs[1] = disable
        funcs.active = funcs[2] = active
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return main, back, bar, funcs, uid

    def add_progressbar(
        self,
        pos: tuple,
        width=250,
        fg="#868686",
        bg="#334ac0",
        back="#f3f3f3",
        fontc="#79b8f8",
        percentage=True,
        text="",
        anchor="nw",
    ):  # 绘制进度条
        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                width = x2 - x1
                width2 = width * per / 100
                y = (y1 + y2) / 2
                self.coords(outline,
                    x1 + self.scale_value(4),
                    y - self.scale_value(3),
                    x2 - self.scale_value(4),
                    y - self.scale_value(3),
                    x2 - self.scale_value(4),
                    y + self.scale_value(3),
                    x1 + self.scale_value(4),
                    y + self.scale_value(3),
                )
                self.coords(back,
                    x1 + self.scale_value(5),
                    y - self.scale_value(2),
                    x2 - self.scale_value(5),
                    y - self.scale_value(2),
                    x2 - self.scale_value(5),
                    y + self.scale_value(2),
                    x1 + self.scale_value(5),
                    y + self.scale_value(2),
                )
                self.coords(progressbar,
                    x1 + self.scale_value(4),
                    y - self.scale_value(3),
                    x1 + self.scale_value(4) + width2,
                    y - self.scale_value(3),
                    x1 + self.scale_value(4) + width2,
                    y + self.scale_value(3),
                    x1 + self.scale_value(4),
                    y + self.scale_value(3),
                )
                self.coords(text, x1 + width / 2, y)
                pos[0] = x1
                pos[1] = y - self.scale_value(7)

        def goto(num: int):
            nonlocal per
            if not 0 <= num <= 100:
                return
            per = num
            pw = width * per / 100
            pw = max(8, pw)
            self.coords(
                progressbar,
                pos[0] + self.scale_value(4),
                pos[1] + self.scale_value(4),
                pos[0] + pw - self.scale_value(4),
                pos[1] + self.scale_value(4),
                pos[0] + pw - self.scale_value(4),
                pos[1] + self.scale_value(11),
                pos[0] + self.scale_value(4),
                pos[1] + self.scale_value(11),
            )
            if percentage:
                self.itemconfig(text, text=str(per) + "%")
            self.update_idletasks()

        def now_running():
            self.itemconfig(text, fill=fontc)
            self.itemconfig(back, outline=fg)
            self.itemconfig(progressbar, outline=bg, fill=bg)

        def now_paused(fg="#868686", bg="#9d5d00", fontc="#cdcdcd"):
            self.itemconfig(text, fill=fontc)
            self.itemconfig(back, outline=fg)
            self.itemconfig(progressbar, outline=bg, fill=bg)

        def now_error(fg="#868686", bg="#c42b1c", fontc="#cdcdcd"):
            self.itemconfig(text, fill=fontc)
            self.itemconfig(back, outline=fg)
            self.itemconfig(progressbar, outline=bg, fill=bg)

        pos = list(pos)
        per = 0  # 当前进度
        outline = self.__ui_polygon(
            ((pos[0] + self.scale_value(4), pos[1] + self.scale_value(4)), (pos[0] + width - self.scale_value(4), pos[1] + self.scale_value(11))),
            outline=fg,
            fill=fg,
            width=self.TINUI_RADIUS_SMALL,
        )
        uid = TinUIString(f"progressbar-{outline}")
        self.itemconfig(outline, tags=uid)
        back = self.__ui_polygon(
            ((pos[0] + self.scale_value(5), pos[1] + self.scale_value(5)), (pos[0] + width - self.scale_value(5), pos[1] + self.scale_value(10))),
            outline=back,
            fill=back,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        progressbar = self.__ui_polygon(
            ((pos[0] + self.scale_value(4), pos[1] + self.scale_value(4)), (pos[0] + self.scale_value(4), pos[1] + self.scale_value(11))),
            outline=bg,
            fill=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        pro_tagname = "progressbar>" + str(back)
        self.addtag_withtag(progressbar, pro_tagname)
        # 是否显示默认文本
        if percentage:
            text = self.create_text(
                (pos[0] + width // 2, pos[1] + self.scale_value(7)),
                anchor="center",
                text="0%",
                fill=fontc,
                font="{Segoe UI} 10",
                tags=uid,
            )
        else:
            text = self.create_text(
                (pos[0] + width // 2, pos[1] + self.scale_value(7)),
                anchor="center",
                text=text,
                fill=fontc,
                font="{Segoe UI} 10",
                tags=uid,
            )
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        pos[0] += dx
        pos[1] += dy
        del dx, dy
        funcs = FuncList(3)
        funcs.now_running = funcs[0] = now_running
        funcs.now_paused = funcs[1] = now_paused
        funcs.now_error = funcs[2] = now_error
        uid.layout = __layout
        return outline, back, pro_tagname, text, goto, funcs, uid

    def add_table(
        self,
        pos: tuple,
        outline="#E1E1E1",
        fg="black",
        bg="white",
        data=[["1", "2", "3"], ["a", "b", "c"]],
        minwidth=100,
        maxwidth=300,
        font=None,
        headbg="#d9ebf9",
        anchor="nw",
    ):  # 绘制表格
        def get_max_height(widths: dict):
            height = 0
            for i in widths.values():
                height = i[1] if i[1] > height else height
            # 重新绘制
            for back in widths.keys():
                x1, y1, x2 = widths[back][2]
                y2 = y1 + height
                self.coords(widths[back][0], x1, y1, x2, y2)
                self.tkraise(widths[back][3])
            return height
        font = font or self.__get_font()
        end_x, end_y = pos  # 起始位置
        height, relheight = 0, 0
        line_width = {}  # 获取每列的固定宽度
        count = 1
        ti_list = []
        uid = TinUIString(f"table-{uuid.uuid1()}")
        for i in data[0]:
            title = self.create_text(
                (end_x, end_y), anchor="nw", text=i, fill=fg, font=font, width=maxwidth
            )
            self.itemconfig(title, tags=uid)
            bbox = self.bbox(title)
            if bbox[2] - bbox[0] <= minwidth:
                width = minwidth
            else:
                width = bbox[2] - bbox[0]
            line_width[count] = width
            height = bbox[3] - bbox[1]
            relheight = height if height > relheight else relheight
            ti_back = self.create_rectangle(
                (end_x - 1, end_y, end_x + width, end_y + height),
                outline="",
                fill="",
                tags=uid,
            )
            ti_list.append((ti_back, end_x - 1, end_y, end_x + width))
            end_x = end_x + width + 2
            count += 1
            self.tkraise(title)
        for i in ti_list:  # 保持表头高度一致
            self.coords(i[0], i[1], i[2], i[3], i[2] + relheight)
        end_y = pos[1] + relheight + 1
        v_endx, v_endy = pos[0], end_y + 2
        for line in data[1:]:
            count = 1
            a_dict = {}
            end_x = pos[0]
            height = 0
            for a in line:
                width = line_width[count]
                cont = self.create_text(
                    (end_x, end_y),
                    anchor="nw",
                    text=a,
                    fill=fg,
                    width=width,
                    font=font,
                    tags=uid,
                )
                bbox = self.bbox(cont)
                height = bbox[3] - bbox[1]
                back = self.create_rectangle(
                    (end_x - 1, end_y, end_x + width, end_y + height),
                    outline=bg,
                    fill=bg,
                    tags=uid,
                )
                self.tkraise(cont)
                a_dict[count] = (
                    back,
                    height,
                    (end_x - 1, end_y, end_x + width),
                    cont,
                )  # (end_x,end_y,width)为重新绘制确定位置范围
                end_x = end_x + width + 2
                count += 1
            height = get_max_height(a_dict)
            end_y = end_y + height + 1
            last_line = self.create_line(
                (pos[0], end_y - 1, end_x, end_y - 1), fill=outline, tags=uid
            )
        self.delete(last_line)  # 删除最后一行水平分割线
        for i in ti_list[1:]:  # 竖直分割线
            self.create_line(
                (i[1] - 1, pos[1], i[1] - 1, end_y), fill=outline, tags=uid
            )
        all_back = self.__ui_polygon(
            (pos, (end_x - 1, end_y - 1)),
            width=self.TINUI_RADIUS_SMALL,
            outline=headbg,
            fill=headbg,
            tags=uid,
        )
        outline_back = self.__ui_polygon(
            ((pos[0] - 1, pos[1] - 1), (end_x, end_y)),
            width=self.TINUI_RADIUS_SMALL,
            outline=outline,
            fill=outline,
            tags=uid,
        )
        value_back = self.__ui_polygon(
            ((v_endx, v_endy), (end_x - 1, end_y - 1)),
            width=self.TINUI_RADIUS_SMALL,
            outline=bg,
            fill=bg,
            tags=uid,
        )
        self.lower(value_back)
        self.lower(all_back)
        self.lower(outline_back)
        self.__auto_anchor(uid, pos, anchor)
        del (
            end_x,
            end_y,
            height,
            relheight,
            line_width,
            count,
            ti_list,
            v_endx,
            v_endy,
            a_dict,
        )
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return uid

    def add_onoff(
        self,
        pos: tuple,
        fg="#5a5a5a",
        bg="#ededed",
        activefg="#575757",
        activebg="#e5e5e5",
        onactivefg="#ffffff",
        onactivebg="#1975c5",
        onfg="#FFFFFF",
        onbg="#3041d8",
        anchor="nw",
        bd: int = 40,
        command=None,
    ):  # 绘制开关控件
        def __on():
            nonlocal nowstate
            nowstate = True
            if command != None:
                command(True)

        def __off():
            nonlocal nowstate
            nowstate = False
            if command != None:
                command(False)

        def __left30():
            f = lambda: self.move(state, -self.scale_value(1), 0)
            for i in range(0, int(bd / 4 * 3)):
                self.after(i * 5, f)

        def __right30():
            f = lambda: self.move(state, self.scale_value(1), 0)
            for i in range(0, int(bd / 4 * 3)):
                self.after(i * 5, f)

        def __on_click(event):
            if not nowstate:
                self.itemconfig(state, fill=onfg)
                __right30()
                self.itemconfig(back, fill=onbg)
                self.itemconfig(outline, fill=onbg)
                __on()
            else:
                self.itemconfig(state, fill=fg)
                __left30()
                self.itemconfig(back, fill=bg)
                self.itemconfig(outline, fill=fg)
                __off()

        def mouse_in(event):
            if nowstate:
                self.itemconfig(state, fill=onactivefg)
                self.itemconfig(back, fill=onactivebg)
                self.itemconfig(outline, fill=onactivebg)
            else:
                self.itemconfig(state, fill=activefg)
                self.itemconfig(back, fill=activebg)
                self.itemconfig(outline, fill=activefg)

        def mouse_out(event):
            if nowstate:
                self.itemconfig(state, fill=onfg)
                self.itemconfig(back, fill=onbg)
                self.itemconfig(outline, fill=onbg)
            else:
                self.itemconfig(state, fill=fg)
                self.itemconfig(back, fill=bg)
                self.itemconfig(outline, fill=fg)

        def on():  # 开启
            if not nowstate:
                self.itemconfig(state, fill=onfg)
                __right30()
                self.itemconfig(back, fill=onbg)
                self.itemconfig(outline, fill=onbg)
            __on()

        def off():  # 关闭
            if nowstate:
                self.itemconfig(state, fill=fg)
                __left30()
                self.itemconfig(back, fill=bg)
                self.itemconfig(outline, fill=fg)
            __off()

        def disable(dfg="#f0f0f0", dbg="#bfbfbf"):  # 禁用
            self.itemconfig(uid, state="disable")
            self.itemconfig(state, fill=dfg)
            self.itemconfig(outline, fill=dbg)
            self.itemconfig(back, fill=dbg)

        def active():  # 启用
            self.itemconfig(uid, state="normal")
            if nowstate:
                self.itemconfig(state, fill=onfg)
                self.itemconfig(back, fill=onbg)
                self.itemconfig(outline, fill=onbg)
            else:
                self.itemconfig(state, fill=fg)
                self.itemconfig(back, fill=bg)
                self.itemconfig(outline, fill=fg)

        nowstate = False
        back = self.create_text(
            pos,
            text="\uec11",
            font=f"{{Segoe Fluent Icons}} {bd}",
            fill=bg,
            anchor="nw",
        )
        uid = TinUIString(f"onoff-{back}")
        self.itemconfig(back, tags=uid)
        outline = self.create_text(
            pos,
            text="\uec12",
            font=f"{{Segoe Fluent Icons}} {bd}",
            fill=fg,
            tags=uid,
            anchor="nw",
        )
        self.__auto_anchor(uid, pos, anchor)
        bbox = self.bbox(outline)
        state = self.create_text(
            (bbox[0] + self.scale_value((bd / 10 * 3) + 1), (bbox[1] + bbox[3]) / 2 - 1),
            text="\uf127",
            font="{Segoe Fluent Icons} " + str(int(bd / 4)),
            fill=fg,
            tags=uid,
        )
        self.tag_bind(uid, "<Button-1>", __on_click)
        self.tag_bind(uid, "<Enter>", mouse_in)
        self.tag_bind(uid, "<Leave>", mouse_out)
        del bbox
        funcs = FuncList(4)
        funcs.on = on
        funcs.off = off
        funcs.disable = disable
        funcs.active = active
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return state, back, outline, funcs, uid

    def add_spinbox(
        self,
        pos: tuple,
        width=120,
        data=("3", "2", "1"),
        now="",
        fg="#1b1b1b",
        bg="#fefefe",
        line="#e5e5e5",
        activefg="#1a1a1a",
        activebg="#fafafa",
        onfg="#868686",
        onbg="#f3f3f3",
        boxfg="#5f5f5f",
        boxbg="#f9f9f9",
        boxactivefg="#5b5b5b",
        boxactivebg="#f0f0f0",
        font=None,
        anchor="nw",
        command=None,
    ):  # 绘制选值框
        def updata(event):
            val = check_in_data()
            if val[0] == True:
                datanum.num = data.index(val[1])
            index = datanum.num - 1
            if index < 0:
                return
            datanum.num -= 1
            wentry.delete(0, "end")
            wentry.insert(0, data[index])
            if command != None:
                result = TinUIString(data[index])
                result.num = index
                command(result)

        def downdata(event):
            val = check_in_data()
            if val[0] == True:
                datanum.num = data.index(val[1])
            index = datanum.num + 1
            if index > maxnum:
                return
            datanum.num += 1
            wentry.delete(0, "end")
            wentry.insert(0, data[index])
            if command != None:
                result = TinUIString(data[index])
                result.num = index
                command(result)

        def return_data(event):
            val = check_in_data()
            if val[0] == True:
                if command != None:
                    result = TinUIString(val[1])
                    result.num = data.index(val[1])
                    command(result)

        def mouse_in(event):
            wentry.config(bg=activebg, fg=activefg)
            self.itemconfig(back, outline=activebg, fill=activebg)

        def mouse_out(event):
            wentry.config(bg=bg, fg=fg)
            self.itemconfig(back, outline=bg, fill=bg)

        def _change_data(event):
            self.itemconfig(cui, state="normal")
            self.lift(cui)

        def check_in_data():
            val = wentry.get()
            if val in data:
                return True, val
            else:
                return False, val
        font = font or self.__get_font()
        if bg == "":
            bg = self["background"]
        wentry = Entry(
            self,
            font=font,
            fg=fg,
            highlightthickness=0,
            insertwidth=self.scale_value(1),
            bd=0,
            bg=bg,
            relief="flat",
            insertbackground=fg,
        )
        if now == "" or now not in data:
            now = data[0]
        wentry.insert(0, now)
        entry = self.create_window(pos, window=wentry, width=width, anchor="nw")
        # self.windows.append(wentry)
        uid = TinUIString(f"spinbox-{entry}")
        self.itemconfig(entry, tags=uid)
        _font = tkfont.Font(font=font)
        font_size = str(_font.cget("size"))
        _, y1, _, y2 = self.bbox(entry)
        # 调节按钮触发调节按钮
        button = self.add_button2(
            (pos[0] + width, (y1 + y2) / 2),
            anchor="w",
            text="\uec8f",
            linew=1,
            line="",
            activeline="",
            online="",
            fg=fg,
            bg="",
            activefg=activefg,
            activebg="",
            onfg=onfg,
            onbg="",
            font="{Segoe Fluent Icons} " + font_size,
            command=_change_data,
        )
        self.addtag_withtag(uid, button[-1])
        backbbox = self.bbox(uid)
        back = self.__ui_polygon(
            ((backbbox[0] + 2, backbbox[1] + 4), (backbbox[2] - 3, backbbox[3] - 5)),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        outline = self.__ui_polygon(
            ((backbbox[0] + 1, backbbox[1] + 3), (backbbox[2] - 2, backbbox[3] - 4)),
            fill=line,
            outline=line,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        # 隐藏的调节按钮
        cui = uid + "_cui"
        button1 = self.add_button2(
            (pos[0] + width + 2, (y1 + y2) / 2),
            anchor="sw",
            text="\ue70e",
            linew=1,
            line=boxbg,
            activeline=boxactivebg,
            fg=boxfg,
            bg=boxbg,
            activefg=boxactivefg,
            activebg=boxactivebg,
            onfg=onfg,
            onbg=onbg,
            online=onbg,
            font="{Segoe Fluent Icons} " + font_size,
            command=updata,
        )
        button2 = self.add_button2(
            (pos[0] + width + 2, (y1 + y2) / 2),
            anchor="nw",
            text="\ue70d",
            linew=1,
            line=boxbg,
            activeline=boxactivebg,
            fg=boxfg,
            bg=boxbg,
            activefg=boxactivefg,
            activebg=boxactivebg,
            onfg=onfg,
            onbg=onbg,
            online=onbg,
            font="{Segoe Fluent Icons} " + font_size,
            command=downdata,
        )
        cuiback = self.add_back((0, 0), (button1[-1], button2[-1]), fg=boxbg, bg=boxbg)
        self.addtag_withtag(uid, button1[-1])
        self.addtag_withtag(uid, button2[-1])
        self.addtag_withtag(uid, cuiback)
        self.addtag_withtag(cui, button1[-1])
        self.addtag_withtag(cui, button2[-1])
        self.addtag_withtag(cui, cuiback)
        self.tag_bind(cuiback, "<Leave>", lambda _: self.itemconfig(cui, state="hidden"))
        self.tag_bind(cui, "<Enter>", _change_data)
        self.itemconfig(cui, state="hidden")
        self.tkraise(back)
        self.tkraise(entry)
        self.tkraise(button[-1])
        self.tkraise(cuiback)
        self.tkraise(button1[-1])
        self.tkraise(button2[-1])
        datanum = TinUINum()
        datanum.num = data.index(now)  # 记录数据位置
        maxnum = len(data) - 1  # 最大位置
        self.__auto_anchor(uid, pos, anchor)
        wentry.bind("<Enter>", mouse_in)
        wentry.bind("<Leave>", mouse_out)
        wentry.bind("<Button-1>", mouse_out)
        wentry.bind("<Return>", return_data)
        del _font, font_size, y1, y2
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return wentry, button1, button2, back, outline, button, uid

    def add_scalebar(
        self,
        pos: tuple,
        width=200,
        fg="#4554dc",
        activefg="#4554dc",
        bg="#868686",
        buttonbg="#ffffff",
        buttonoutline="#cccccc",
        data=(1, 2, 3, 4, 5),
        start=1,
        direction="x",
        anchor="nw",
        command=None,
    ):  # 绘制调节框
        def mousedown(event):
            if direction == "x":
                scale.startpos = self.canvasx(event.x)
            else:  # y方向
                scale.startpos = self.canvasy(event.y)
            self.itemconfig(button_fore, text="\ueccc")

        def drag(event):
            if direction == "x":
                current_pos = self.canvasx(event.x)
                move = current_pos - scale.startpos
                if current_pos < pos[0] or current_pos > pos[0] + width:
                    return
                self.move(button, move, 0)
                self.coords(name, pos[0], pos[1] + 8, current_pos, pos[1] + 8)
                scale.startpos = current_pos
            else:  # y方向
                current_pos = self.canvasy(event.y)
                move = current_pos - scale.startpos
                if current_pos < pos[1] or current_pos > pos[1] + width:
                    return
                self.move(button, 0, move)
                self.coords(name, pos[0] + 8, pos[1] + width, pos[0] + 8, current_pos)
                scale.startpos = current_pos

        def check(event):
            nonlocal nowselect
            self.itemconfig(button_fore, text="\ue915")  # 小号圆点
            bbox = self.coords(button)
            if direction == "x":
                move = min(max(bbox[0], pos[0]), pos[0] + width)
                self.move(button, move - bbox[0], 0)
            else:  # y方向
                move = min(max(bbox[1], pos[1]), pos[1] + width)
                self.move(button, 0, move - bbox[1])
            # 计算最近的刻度位置
            rend = min(dash, key=lambda x: abs(x - move))
            nowselect = dash.index(rend)
            select(nowselect, False)
            if command is not None:
                command(data[nowselect])

        def checkval(event):
            bbox = self.coords(button)
            if direction == "x":
                move = self.canvasx(event.x)
                self.coords(name, pos[0], pos[1] + 8, move, pos[1] + 8)
                self.move(button, move - bbox[0], 0)
            else:  # y方向
                move = self.canvasy(event.y)
                self.coords(name, pos[0] + 8, pos[1] + width, pos[0] + 8, move)
                self.move(button, 0, move - bbox[1])
            check(event)

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                pos[0] += dx
                pos[1] += dy
                rewrite_dash(dx, dy)
            else:
                if direction == "x":
                    dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "w")
                    pos[0] += dx
                    pos[1] += dy
                    width = x2 - pos[0]
                    dash_t = width / (len(data) - 1)
                    s = x1
                    dash.clear()
                    dash.append(s)
                    for _ in data[1:]:
                        s += dash_t
                        dash.append(s)
                    self.coords(back, pos[0], pos[1] + 8, x2, pos[1] + 8)
                    self.coords(name, pos[0], pos[1] + 8, dash[nowselect], pos[1] + 8)
                else:  # y方向
                    dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "n")
                    pos[0] += dx
                    pos[1] += dy
                    width = y2 - pos[1]
                    dash_t = width / (len(data) - 1)
                    s = y2
                    dash.clear()
                    dash.append(s)
                    for _ in data[1:]:
                        s -= dash_t
                        dash.append(s)
                    self.coords(back, pos[0] + 8, pos[1], pos[0] + 8, y2)
                    self.coords(name, pos[0] + 8, pos[1], pos[0] + 8, dash[nowselect])
                select(nowselect, False)

        def rewrite_dash(dx, dy):
            # 重写刻度位置
            if direction == "x":
                for i in range(len(dash)):
                    dash[i] += dx
            else:  # y方向
                for i in range(len(dash)):
                    dash[i] += dy

        def select(num, send=True):
            nonlocal nowselect
            nowselect = num
            if direction == "x":
                move = dash[num] - self.coords(button)[0]
                self.move(button, move, 0)
                self.coords(name, pos[0], pos[1] + 8, dash[num], pos[1] + 8)
            else:  # y方向
                move = dash[num] - self.coords(button)[1]
                self.move(button, 0, move)
                self.coords(name, pos[0] + 8, pos[1] + width, pos[0] + 8, dash[num])
            if command and send:
                command(data[num])

        def disable(sign="#C8C8C8"):
            self.itemconfig(button_fore, state="disable", fill=sign)
            self.itemconfig(back, state="disable")
            self.itemconfig(name, state="disable", fill=sign)
            self.itemconfig(uid, state="disable")

        def _active():
            self.itemconfig(uid, state="normal")
            self.itemconfig(button_fore, state="normal", fill=fg)
            self.itemconfig(back, state="normal")
            self.itemconfig(name, state="normal", fill=fg)

        scale = TinUINum()  # 记录数据结构体
        # 计算刻度位置
        dash_t = width / (len(data) - 1)
        # 创建背景线
        if direction == "x":
            back = self.create_line(
                (pos[0], pos[1] + 8, pos[0] + width, pos[1] + 8),
                fill=bg,
                width=self.scale_value(3,True),
                capstyle="round",
            )
            s = pos[0]  # 调节线段起点
            dash = [s]  # 调节线段的终点位置
            for _ in data[1:]:
                s += dash_t
                dash.append(s)
        else:  # y方向
            back = self.create_line(
                (pos[0] + 8, pos[1] + width, pos[0] + 8, pos[1]),
                fill=bg,
                width=self.scale_value(3,True),
                capstyle="round",
            )
            s = pos[1] + width
            dash = [s]
            for _ in data[1:]:
                s -= dash_t
                dash.append(s)
        uid = TinUIString(f"scalebar-{back}")
        self.itemconfig(back, tags=uid)
        self.tag_bind(back, "<Button-1>", checkval)
            
        # 创建活动线
        nowselect = start  # 当前选项
        if direction == "x":
            active = self.create_line(
                (pos[0], pos[1] + 8, dash[start], pos[1] + 8),
                fill=fg,
                width=self.scale_value(3,True),
                tags=uid,
                capstyle="round",
            )
        else:  # y方向
            active = self.create_line(
                (pos[0] + 8, pos[1] + width, pos[0] + 8, dash[start]),
                fill=fg,
                width=self.scale_value(3,True),
                tags=uid,
                capstyle="round",
            )
        name = "scaleactive" + str(active)
        self.tag_bind(name, "<Button-1>", checkval)
        self.addtag_withtag(name, active)
        # 创建滑块按钮
        button = f"scalebutton{back}"
        if direction == "x":
            self.create_text(
                (dash[start] + 9, pos[1] + 9),
                text="\uf127",
                font="{Segoe Fluent Icons} 12",
                fill=buttonbg,
                tags=(uid, button),
            )  # backbutton
            self.create_text(
                (dash[start] + 9, pos[1] + 9),
                text="\uecca",
                font="{Segoe Fluent Icons} 12",
                fill=buttonoutline,
                tags=(uid, button),
            )  # button outline
            button_fore = self.create_text(
                (dash[start] + 9, pos[1] + 9),
                text="\ue915",
                font="{Segoe Fluent Icons} 12",
                fill=fg,
                tags=(uid, button),
            )
        else:  # y方向
            self.create_text(
                (pos[0] + 8, dash[start] + 9),
                text="\uf127",
                font="{Segoe Fluent Icons} 12",
                fill=buttonbg,
                tags=(uid, button),
            )
            self.create_text(
                (pos[0] + 8, dash[start] + 9),
                text="\uecca",
                font="{Segoe Fluent Icons} 12",
                fill=buttonoutline,
                tags=(uid, button),
            )
            button_fore = self.create_text(
                (pos[0] + 8, dash[start] + 9),
                text="\ue915",
                font="{Segoe Fluent Icons} 12",
                fill=fg,
                tags=(uid, button),
            )
        self.tag_bind(
            button, "<Enter>", lambda _: self.itemconfig(button_fore, fill=activefg)
        )
        self.tag_bind(
            button, "<Leave>", lambda _: self.itemconfig(button_fore, fill=fg)
        )
        self.tag_bind(button, "<Button-1>", mousedown)
        self.tag_bind(button, "<B1-Motion>", drag)
        self.tag_bind(button, "<ButtonRelease-1>", check)  # 矫正位置
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        pos = list(pos)
        pos[0] += dx
        pos[1] += dy
        rewrite_dash(dx, dy)
        del s, dash_t, dx, dy
        funcs = FuncList(3)
        funcs.select = funcs[0] = select
        funcs.disable = funcs[1] = disable
        funcs._active = funcs[2] = _active
        uid.layout = __layout
        return name, back, button, funcs, uid

    def add_menubar(
        self,
        cid="all",
        bind="<Button-3>",
        font=None,
        fg="#1b1b1b",
        bg="#fbfbfc",
        line="#cccccc",
        activefg="#191919",
        activebg="#f0f0f0",
        activeline="#f0f0f0",
        onfg="#5d5d5d",
        onbg="#f5f5f5",
        online="#e5e5e5",
        cont=(("command", print), "-"),
        tran="",
    ):  # 绘制菜单
        """cont格式
        (('名称',绑定的函数（至少接受event参数）),#常规格式
        '-',#分割线
        ...
        )
        """

        def endy():  # 获取最低位置
            pos = bar.bbox("all")
            return 0 if pos == None else pos[3] + self.scale_value(10)

        def repaint():  # 重新绘制以适配
            maxwidth = max(widths)
            for back in backs:
                if len(back) == 2:
                    pos = bar.bbox(back[0])
                    bar_coords = (
                        self.scale_value(5),
                        pos[1] + self.scale_value(4),
                        maxwidth,
                        pos[1] + self.scale_value(4),
                        maxwidth,
                        pos[3] - self.scale_value(4),
                        self.scale_value(5),
                        pos[3] - self.scale_value(4),
                    )
                    bar_coords_2 = (
                        self.scale_value(6),
                        pos[1] + self.scale_value(5.),
                        maxwidth,
                        pos[1] + self.scale_value(5.),
                        maxwidth,
                        pos[3] - self.scale_value(5.),
                        self.scale_value(6),
                        pos[3] - self.scale_value(5.),
                    )
                    bar.coords(back[0], bar_coords_2)
                    bar.coords(back[1], bar_coords)
                elif len(back) == 4:
                    pos = bar.bbox(back[1])
                    bar_coords = (
                        5,
                        pos[1] + 4.5,
                        maxwidth + 5 - 4.5,
                        pos[1] + 4.5,
                        maxwidth + 5 - 4.5,
                        pos[3] - 4.5,
                        5,
                        pos[3] - 4.5,
                    )
                    bar_coords_2 = (
                        6,
                        pos[1] + 5.5,
                        maxwidth + 4 - 4.5,
                        pos[1] + 5.5,
                        maxwidth + 4 - 4.5,
                        pos[3] - 5.5,
                        6,
                        pos[3] - 5.5,
                    )
                    bar.coords(back[1], bar_coords_2)
                    bar.coords(back[2], bar_coords)
                    bbox = bar.bbox(back[3])
                    bar.moveto(back[3], maxwidth - bbox[2] + bbox[0])
            for sep in seps:
                pos = bar.bbox(sep)
                bar.coords(sep, (1, pos[1], 5 + maxwidth, pos[1]))

        def readyshow():  # 计算显示位置
            allpos = bar.bbox("all")
            # 菜单尺寸
            winw = allpos[2] - allpos[0] + 35
            winh = allpos[3] - allpos[1] + 35
            # 屏幕尺寸
            maxx = self.winfo_screenwidth()
            maxy = self.winfo_screenheight()
            wind.data = (maxx, maxy, winw, winh)
            bar.move("all", 0, self.scale_value(14))

        def show(event):  # 显示的起始位置
            # 初始位置
            maxx, maxy, winw, winh = wind.data
            sx, sy = event.x_root, event.y_root
            if sx + winw > maxx:
                x = sx - winw
            else:
                x = sx
            if sy + winh > maxy:
                y = sy - winh
            else:
                y = sy
            menu.geometry(f"{winw + self.scale_value(30)}x{winh + self.scale_value(20)}+{x}+{y}")
            menu.attributes("-alpha", 0)
            menu.deiconify()
            it = 0
            for i in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1):
                menu.after(it * 20, lambda alpha=i: __show(alpha))
                it += 1

        def unshow(event):  # 隐藏菜单
            menu.withdraw()

        def __show(alpha):
            menu.attributes("-alpha", alpha)
            menu.update_idletasks()
            if alpha == 1:
                menu.focus_set()
        font = font or self.__get_font()
        self.tag_bind(cid, bind, show, True)
        menu, bar = self.__ui_toplevel(0, 0, self.__tran_color(tran, line), unshow)
        wind = TinUINum()  # 记录数据
        backs = []  # 按钮
        funcs = []  # 按钮函数接口
        seps = []  # 分割线
        widths = []  # 寻找最宽位置
        for i in cont:  # 添加菜单内容
            if i == "-":
                _endy = endy()
                sep = bar.create_line((self.scale_value(5), _endy, self.scale_value(20), _endy), fill=line, width=self.scale_value(3,True))
                seps.append(sep)
            elif type(i[1]) in (list, tuple):
                # 嵌套菜单，只接受列表或元组，不接受集合等
                button = bar.add_menubutton(
                    (self.scale_value(5), endy() - self.scale_value(5)),
                    i[0],
                    icon,
                    "x",
                    fg,
                    bg,
                    bg,
                    3,
                    activefg,
                    activebg,
                    activebg,
                    onfg,
                    onbg,
                    onbg,
                    font=font,
                    cont=i[1],
                    tran=tran,
                )
                backs.append((button[0], button[1], button[2], button[-1]+'widget'))
                funcs.append(button[3])
                pos = bar.bbox(button[1])
                width = pos[2] - pos[0]
                widths.append(width)
            elif callable(i[1]) or i[1] is None:
                if len(i) == 3:
                    icon = i[2]
                else:
                    icon = None
                button = bar.add_button2(
                    (0, endy() - 13),
                    i[0],
                    icon,
                    "left",
                    fg,
                    bg,
                    bg,
                    3,
                    activefg,
                    activebg,
                    activeline,
                    onfg,
                    onbg,
                    online,
                    font=font,
                    command=lambda event, i=i: (menu.withdraw(), i[1](event)),
                )
                backs.append((button[1], button[2]))
                funcs.append(button[3])
                pos = bar.bbox(button[1])
                width = pos[2] - pos[0]
                widths.append(width)
        repaint()
        readyshow()
        # 绘制圆角边框
        bbox = bar.bbox("all")
        x1 = bbox[0]
        x2 = bbox[0] + max(widths) + self.scale_value(8)
        mback = bar.__ui_polygon(
            ((x1 + self.scale_value(9), bbox[1] + self.scale_value(5)), (x2 - self.scale_value(5), bbox[3] - self.scale_value(5))),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_LARGE,
        )
        mline = bar.__ui_polygon(
            ((x1 + self.scale_value(8), bbox[1] + self.scale_value(4)), (x2 - self.scale_value(4), bbox[3] - self.scale_value(4))),
            fill=bg,
            outline=line,
            width=self.TINUI_RADIUS_LARGE,
        )
        bar.lower(mback)
        bar.lower(mline)
        bar.move("all", self.scale_value(12), self.scale_value(5))
        menu.wind = wind  # 给menubutton用
        return menu, bar, funcs

    def add_tooltip(
        self,
        uid,
        text="",
        fg="#3b3b3b",
        bg="#e7e7e7",
        outline="#3b3b3b",
        font=None,
        tran="",
        delay=0,
        width=400,
        pos=None,
        anchor=None,
    ):  # 绘制窗口提示框
        def show_toti(event, flag=True):
            nonlocal timethread, first
            if first:
                first = False
                first_create()
            if delay != 0 and flag:
                timethread = self.after(delay * 1000, show_toti, event, None)
                return
            sx, sy = event.x_root, event.y_root
            if sx + width > maxx:
                x = sx - width
            else:
                x = sx
            if sy + height > maxy:
                y = sy - height
            else:
                y = sy
            toti.geometry(f"{width + 20}x{height + 20}+{x}+{y}")
            toti.deiconify()

        def hide_toti(event):
            if delay != 0:
                self.after_cancel(timethread)
            toti.withdraw()

        def first_create():  # 首次使用时创建
            nonlocal toti, bar, bbox, width, height
            toti, bar = self.__ui_toplevel(
                0, 0, self.__tran_color(tran, outline), hide_toti
            )
            info = bar.create_text(
                (10, 10), text=text, fill=fg, width=width, font=font, anchor="nw"
            )
            bbox = list(bar.bbox(info))
            width = bbox[2] - bbox[0] + 10
            height = bbox[3] - bbox[1] + 10
            bbox[0] += 5
            bbox[1] += 5
            bbox[2] -= 5
            bbox[3] -= 5
            bar.__ui_polygon(
                ((bbox[0] - 1, bbox[1] - 1), (bbox[2] + 1, bbox[3] + 1)),
                fill=outline,
                outline=outline,
                width=17,
            )  # tline
            bar.__ui_polygon(
                ((bbox[0], bbox[1]), (bbox[2], bbox[3])), fill=bg, outline=bg, width=17
            )  # back
            bar.tkraise(info)
            toti.attributes("-alpha", 0.9)  # 透明度90%

        def get_return():
            return toti, bar
        font = font or self.__get_font()
        toti = None
        bar = None
        bbox = None
        width = None
        height = None
        # 屏幕尺寸
        maxx = self.winfo_screenwidth()
        maxy = self.winfo_screenheight()
        # 绑定事件
        first = True
        self.tag_bind(uid, "<Enter>", show_toti, True)
        self.tag_bind(uid, "<Leave>", hide_toti, True)
        timethread = None  # 延时计时器
        return get_return

    def add_back(
        self, pos: tuple, uids: tuple = (), fg="", bg="", linew=0, anchor=None
    ):  # 绘制背景或间隔框
        if len(uids) == 0:  # 优先考虑uids参数，没有则使用pos参数
            back = self.create_rectangle(
                (pos[0], pos[1], pos[0] + 1, pos[1] + 1),
                fill=bg,
                outline=fg,
                width=linew,
            )
        else:  # 使用uids参数
            cpos = [None, None, None, None]
            for i in uids:
                bbox = self.bbox(i)
                count = 0
                for p, old in zip(bbox, cpos):
                    if count <= 1:
                        if old == None or p < old:  # 起始位置
                            cpos[count] = p
                    else:
                        if old == None or p > old:  # 最终位置
                            cpos[count] = p
                    count += 1
            back = self.__ui_polygon(
                ((cpos[0] + self.scale_value(2), cpos[1] + self.scale_value(2)), (cpos[2] - self.scale_value(2), cpos[3] - self.scale_value(2))),
                fill=bg,
                outline=fg,
                width=self.TINUI_RADIUS_SMALL + linew,
            )
        self.lower(back)
        return back

    def add_waitbar3(
        self,
        pos: tuple,
        width: int = 200,
        fg="#3041d8",
        bg="#f3f3f3",
        okcolor="#0f7b0f",
        anchor="nw",
    ):  # 绘制带状等待框
        def move(startx, endx, nowwidth):
            if nowwidth - nowmaxwidth > width:  # 一轮动画完成
                start()
                return
            self.coords(bar, (pos[0] + startx, pos[1], pos[0] + endx, pos[1]))
            start(nowwidth + self.scale_value(5))

        def start(nowwidth=0):  # 开始动画
            nonlocal timesep, nowmaxwidth
            if ifok:  # 已完成
                if progress == 100: self.itemconfig(bar, fill=okcolor)
                self.coords(bar, (pos[0], pos[1], pos[0] + width*progress//100, pos[1]))
                return
            if nowwidth == 0:  # 重新定义时间间隔与滑块长度
                if timesep == 10:
                    timesep = 40
                    nowmaxwidth = halfmaxwidth
                else:
                    timesep = 10
                    nowmaxwidth = maxwidth
            if nowwidth <= nowmaxwidth:  # 增长阶段
                self.after(timesep, lambda: move(0, nowwidth, nowwidth))
            elif nowwidth >= width:  # 缩小阶段
                self.after(timesep, lambda: move(nowwidth - nowmaxwidth, width, nowwidth))
            else:  # 平滑阶段。因为取整数，所以平滑阶段无法使用断点判断
                self.after(
                    timesep, lambda: move(nowwidth - nowmaxwidth, nowwidth, nowwidth)
                )

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, maxwidth, halfmaxwidth
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                pos[0] += dx
                pos[1] += dy
            else:
                x2 -= self.scale_value(3,True)
                width = x2 - x1
                maxwidth = (width) // 3 * 2
                halfmaxwidth = maxwidth // 2
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "w")
                pos[0] += dx
                pos[1] += dy
                self.coords(back, pos[0], pos[1], x2, pos[1])
                if ifok:
                    start()

        def stop():  # 停止
            nonlocal ifok
            ifok = True
        def __start():
            nonlocal ifok
            ifok = False
            self.itemconfig(bar, fill=fg)
            start()
        def set_progress(prog:int):
            # prog//100
            nonlocal progress
            progress = prog
            if ifok:
                start()

        ifok = True
        progress = 100 # 内部进度
        timesep = 10  # 时间间隔，快20，慢40
        bbox = (pos[0], pos[1], pos[0] + width, pos[1])
        back = self.create_line(bbox, fill=bg, width=self.scale_value(3,True), capstyle="round")
        uid = TinUIString(f"waitbar3-{back}")
        self.itemconfig(back, tags=uid)
        maxwidth = width // 3 * 2  # 原长为三分之一，快速模式为原长两倍
        halfmaxwidth = maxwidth // 2
        nowmaxwidth = maxwidth # 当前最大宽度
        bar = self.create_line(
            (pos[0], pos[1], pos[0], pos[1]),
            fill=fg,
            width=self.scale_value(3,True),
            capstyle="round",
            tags=uid,
        )
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        pos = list(pos)
        pos[0] += dx
        pos[1] += dy
        del bbox
        funcs = FuncList(3)
        funcs.start = __start
        funcs.stop = stop
        funcs.progress = set_progress
        uid.layout = __layout
        return back, bar, funcs, uid

    def add_textbox(
        self,
        pos: tuple,
        width: int = 200,
        height: int = 200,
        text: str = "",
        anchor="nw",
        font=None,
        fg="black",
        bg="white",
        scrollbar=False,
        outline="#63676b",
        onoutline="#3041d8",
        scrollbg="#f0f0f0",
        scrollcolor="#999999",
        scrollon="#89898b",
    ):  # 绘制文本框
        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                if scrollbar:
                    cid.move(dx, dy, height)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                height = y2 - y1
                if scrollbar:
                    width2 = x2 - x1 - self.scale_value(20)
                    dw = width2 - width
                    dx += dw
                    width = width2
                    self.move(cid, dw, 0)
                    cid.move(dx, dy, height)
                else:
                    width = x2 - x1 - self.scale_value(4)
                self.itemconfig(cavui, width=width, height=height - self.scale_value(7))
                coords = self.coords(line)
                coords[2] = coords[4] = x1 + width + self.scale_value(1)
                coords[5] = coords[7] = y2 - self.scale_value(6)
                self.coords(line, coords)
                coords = self.coords(back)
                coords[2] = coords[4] = x1 + width
                coords[5] = coords[7] = y2 - self.scale_value(7)
                self.coords(back, coords)

        def focus_in(event):
            self.itemconfig(line, outline=onoutline)

        def focus_out(event):
            self.itemconfig(line, outline=outline)

        def get(start="1.0", end="end"):  # 获取输入
            return textbox.get(start, end)

        def delete(start="1.0", end="end"):  # 删除
            textbox.delete(start, end)

        def config(**kw):  # 设置样式
            textbox.config(**kw)
        font = font or self.__get_font()
        textbox = Text(
            self,
            font=font,
            fg=fg,
            bg=bg,
            borderwidth=0,
            highlightthickness=0,
            relief="flat",
            insertwidth=self.scale_value(1),
        )
        textbox.bind("<FocusIn>", focus_in, True)
        textbox.bind("<FocusOut>", focus_out, True)
        cavui = self.create_window(
            pos, window=textbox, width=width - self.scale_value(2), height=height - self.scale_value(2), anchor="nw"
        )
        uid = TinUIString(f"textbox-{cavui}")
        self.addtag_withtag(uid, cavui)
        textbox.insert(1.0, text)
        line = self.__ui_polygon(
            ((pos[0] + self.scale_value(2), pos[1] + self.scale_value(2)), (pos[0] + width - self.scale_value(5), pos[1] + height - self.scale_value(5))),
            fill=outline,
            outline=outline,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        back = self.__ui_polygon(
            ((pos[0] + self.scale_value(3), pos[1] + self.scale_value(3)), (pos[0] + width - self.scale_value(6), pos[1] + height - self.scale_value(6))),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        if scrollbar:  # 不支持横向滚动自动绑定
            bbox = self.bbox(uid)
            cid = self.add_scrollbar(
                (bbox[2] + self.scale_value(4), bbox[1]),
                textbox,
                bbox[3] - bbox[1],
                "y",
                bg=scrollbg,
                color=scrollcolor,
                oncolor=scrollon,
            )[-1]
            self.addtag_withtag(uid, cid)
            del bbox
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        if scrollbar:
            cid.move(dx, dy, height)
        del dx, dy
        funcs = FuncList(3)
        funcs.get = get
        funcs.delete = delete
        funcs.config = config
        uid.layout = __layout
        return textbox, funcs, uid

    def add_scrollbar(
        self,
        pos: tuple,
        widget,
        height: int = 200,
        direction="y",
        bg="#f0f0f0",
        color="#999999",
        oncolor="#89898b",
        anchor=None,
    ):  # 绘制滚动条
        # 滚动条宽度7px，未激活宽度3px；建议与widget相隔5xp
        font = tkfont.Font(family="{Segoe Fluent Icons}", size=7)
        basewidth = font.measure('\ueddb')
        baseheigth = font.metrics("linespace")
        leave_width_state = True # 当前是否是鼠标离开状态的宽度，在进入和离开操作的最后一步赋值

        def enter():  # 鼠标进入
            nonlocal leave_handle, leave_width_state
            if leave_handle:
                self.after_cancel(leave_handle)
                leave_handle = None
            if leave_animation:
                self.after_cancel(leave_animation)
            self.itemconfig(sc, outline=oncolor, width=basewidth-self.scale_value(2))
            leave_width_state = False

        def all_enter(_):
            self.itemconfig(top, fill=oncolor)
            self.itemconfig(bottom, fill=oncolor)
            self.itemconfig(back, outline=bg)
            enter()

        leave_animation = None
        def leave_target():
            nonlocal leave_handle
            leave_handle = self.after(300, leave)
        def leave(w=basewidth-self.scale_value(2)):  # 鼠标离开
            nonlocal leave_animation, leave_width_state
            leave_animation = None
            self.itemconfig(sc, outline=color, width=w)
            if w != self.scale_value(3,True):
                leave_animation = self.after(32, lambda : leave(w-self.scale_value(1)))
            else:
                leave_width_state = True

        def all_leave(_):
            self.itemconfig(top, fill="")
            self.itemconfig(bottom, fill="")
            self.itemconfig(back, outline="")
            if not leave_width_state:
                leave_target()

        def set_thumb(da, db): # 最终画布坐标，已含渲染偏移
            nonlocal thumb_a
            thumb_a = da
            if mode == "y":
                self.coords(sc, (pos[0] + scale_5, da, pos[0] + scale_5, db))
            else:
                self.coords(sc, (da, pos[1] + scale_5, db, pos[1] + scale_5))

        def _init_track():  # 计算轨道范围，滑块在此区间内活动
            nonlocal track_a, track_b, track_len
            track_a = start + scale_5
            track_b = end - scale_5
            track_len = track_b - track_a
            if track_len < 0:
                track_len = 0.0

        def _refresh_geometry():  # 依据当前可视比例重算滑块长度与行程
            nonlocal thumb_h, travel
            thumb_h = track_len * view_distance
            if thumb_h < min_thumb:
                thumb_h = min_thumb
            elif thumb_h > track_len:
                thumb_h = track_len
            travel = track_len - thumb_h

        def _view_to_pos(vs):  # 可视比例 -> 滑块顶端坐标
            span = 1.0 - view_distance
            if travel <= 0 or span <= 1e-9:
                return track_a
            return track_a + travel * (vs / span)

        def _pos_to_view(top):  # 滑块顶端坐标 -> 可视比例
            span = 1.0 - view_distance
            if travel <= 0 or span <= 1e-9:
                return 0.0
            vs = (top - track_a) / travel * span
            if vs < 0.0:
                return 0.0
            if vs > span:
                vs = span
            return vs

        def set_thumb_by_view(vs):  # 按可视比例重绘滑块
            top = _view_to_pos(vs)
            set_thumb(top, top + thumb_h)

        def _apply_view(vs):  # 立即跳转到指定可视比例
            nonlocal target_y, current_y
            set_thumb_by_view(vs)
            widget_viewto(vs)
            target_y = current_y = vs

        def widget_move(sp, ep):  # 控件控制滚动条滚动
            nonlocal target_y
            if not use_widget:
                return
            _update_cache(sp, ep)
            if not is_animation:
                target_y = view_start
            set_thumb_by_view(view_start)

        def mousedown(event):
            nonlocal use_widget, drag_start
            use_widget = False
            if mode == "y":
                drag_start = self.canvasy(event.y)  # 定义起始纵坐标
            elif mode == "x":
                drag_start = self.canvasx(event.x)  # 横坐标

        def mouseup(_):
            nonlocal use_widget, view_cached
            use_widget = True
            view_cached = False

        def drag(event):
            nonlocal drag_start
            cursor = self.canvasy(event.y) if mode == "y" else self.canvasx(event.x)
            move = cursor - drag_start
            # 滑块顶端位置沿轴存储，横纵判断合一；越界时贴边而非整段放弃
            new_top = thumb_a + move
            if new_top < track_a:
                new_top = track_a
            elif new_top + thumb_h > track_b:
                new_top = track_b - thumb_h
            set_thumb(new_top, new_top + thumb_h)
            drag_start = cursor
            sc_move()

        def topmove(_):  # top
            _page_move(-1)

        def bottommove(_):  # bottom
            _page_move(1)

        def _page_move(sign):  # 上下箭头按钮：翻页
            ensure_cache()
            _apply_view(_clamp(view_start + sign * view_distance))

        def backmove(event):  # back
            cursor = self.canvasy(event.y) if mode == "y" else self.canvasx(event.x)
            # 点击轨道：滑块中心跟随鼠标
            new_top = cursor - thumb_h / 2
            if new_top < track_a:
                new_top = track_a
            elif new_top + thumb_h > track_b:
                new_top = track_b - thumb_h
            set_thumb(new_top, new_top + thumb_h)
            sc_move()

        def sc_move():  # 滚动条控制控件滚动
            nonlocal target_y, current_y
            if travel <= 0:
                return # 极小尺寸防御
            startp = _pos_to_view(thumb_a)
            widget_viewto(startp)
            target_y = current_y = startp

        def anim_frame():
            nonlocal anim_last, is_animation, current_y, target_y, anim_id
            if not is_overflow: # 内容未溢出，复位并停止
                current_y = target_y = 0.0
                is_animation = False
                anim_id = None
                return
            now = time.perf_counter()
            dt = min(now - anim_last, 0.05) # 钳制 50ms，防后台切回产生大量时间差
            anim_last = now
            distance = target_y - current_y
            # 停止阈值随可视比例自适应（约 1 个屏幕像素）
            eps = max(1e-9, view_distance * anim_eps_ratio)
            if abs(distance) <= eps: # 吸附并停止
                current_y = target_y
                widget_viewto(current_y)
                is_animation = False
                anim_id = None
                return
            factor = 1.0 - math.exp(-ease_k * dt * 1000.0) # 帧率无关的指数缓动
            current_y += distance * factor
            widget_viewto(current_y)
            anim_id = widget.after(anim_interval, anim_frame)
        def start_anim():
            nonlocal is_animation, anim_last
            if is_animation:
                return
            is_animation = True
            anim_last = time.perf_counter()
            anim_frame() # 首帧同步执行
        def on_mousewheel(event):# 处理目标控件滚动事件
            nonlocal is_animation, target_y, current_y
            # Shift按下 => 横向滚; 否则 => 纵向滚; 方向不匹配时忽略
            shift_down = bool(event.state & 0x1)
            if shift_down == (mode == "y"):
                return
            # 限制位置
            steps = - event.delta / 120.0 # 归一化高分辨率滚轮按倍数缩放
            steps = max(-3.0, min(3.0, steps)) # [-3, 3]
            if steps == 0.0:
                return
            ensure_cache()
            if not is_overflow:
                return
            current_y = view_start # 与实际视图重同步
            target_y = _clamp(target_y + steps * view_distance * scroll_step)
            start_anim()
            return "break"

        def __move(dx, dy, size):
            nonlocal start, end, height
            pos[0] += dx
            pos[1] += dy
            if mode == "y":
                start += dy
                end = start + size - 2*baseheigth - self.scale_value(10)
                self.move(bottom, 0, size - height)
                coord = self.coords(back)
                coord[3] += size - height
            elif mode == "x":
                start += dx
                end = start + size - 2*basewidth - self.scale_value(10)
                self.move(bottom, size - height, 0)
                coord = self.coords(back)
                coord[2] += size - height
            height = size
            self.coords(back, coord)
            _init_track()
            _refresh_geometry()
            set_thumb_by_view(view_start)

        def _update_cache(sp, ep):
            nonlocal view_start, view_distance, is_overflow, view_cached
            sp, ep = float(sp), float(ep)
            view_start = sp
            view_distance = max(ep - sp, 0.0)
            is_overflow = view_distance < 1.0
            view_cached = True
            _refresh_geometry()
        def ensure_cache():
            # 从未收到回调时（理论上极少发生）惰性查询一次
            if not view_cached:
                _update_cache(*widget_view())

        def _clamp(value):
            upper = max(0.0, 1.0 - view_distance)
            if value < 0.0:
                return 0.0
            if value > upper:
                return upper
            return value
        def set_speed(speed):
            nonlocal scroll_speed, ease_k
            scroll_speed = float(speed)
            ease_k = -math.log(1 - scroll_speed) / 16.0 # 同步推导衰减率
        def set_step(step):
            nonlocal scroll_step
            scroll_step = step
        def moveto(target):
            nonlocal target_y, current_y
            ensure_cache()
            current_y = view_start
            target_y = _clamp(target)
            start_anim()
        pos = list(pos)
        scale_5 = self.scale_value(5, True)
        leave_handle = None # 鼠标离开动画计时器
        is_animation = False # 是否正在动画中
        anim_last = 0.0 # 上一次动画的时间戳
        anim_id = None # 动画计时器句柄
        scroll_speed = 0.21 # 缓动系数（每 16ms 收敛的比例）。
        ease_k = -math.log(1 - 0.21) / 16.0 # 每毫秒衰减率
        scroll_step = 0.15 # 滚动增量（可视比例）
        anim_interval = 12 # 动画帧间隔(ms)
        anim_eps_ratio = 0.002 # 动画停止阈值 = view_distance * anim_eps_ratio（约 1 屏幕像素）
        current_y = 0.0 # 当前位置
        target_y = 0.0 # 目标位置
        view_start = 0.0 # 视图起始位置
        view_distance = 1.0 # 最近一次回调的可视比例
        is_overflow = False # 内容是否溢出可视区
        view_cached = False # 是否收到过回调
        thumb_a = 0.0 # 滑块顶端位置缓存
        thumb_h = 0.0 # 滑块长度（沿轴向）
        track_a = 0.0 # 轨道起点
        track_b = 0.0 # 轨道终点
        track_len = 0.0 # 轨道长度
        travel = 0.0 # 滑块顶端可移动范围
        min_thumb = self.scale_value(12) # 滑块最小可见长度，避免大内容下高度为负而反转
        drag_start = 0.0 # 替代 scroll.start
        if direction.upper() == "X":
            mode = "x"
        elif direction.upper() == "Y":
            mode = "y"
        else:
            return None
        use_widget = True  # 是否允许控件控制滚动条，当该值为真，才允许响应widget_move函数
        if mode == "y":
            back = self.create_polygon(
                (
                    pos[0] + scale_5,
                    pos[1] + scale_5,
                    pos[0] + scale_5,
                    pos[1] + height - scale_5,
                ),
                width=basewidth+self.scale_value(4),
                outline=bg,
            )
            uid = TinUIString(f"scrollbar-{back}")
            self.itemconfig(back, tags=uid)
            top = self.create_text(
                (pos[0] + scale_5, pos[1]),
                text="\ueddb",
                font="{Segoe Fluent Icons} 7",
                anchor="n",
                fill=oncolor,
                tags=uid,
            )
            bottom = self.create_text(
                (pos[0] + scale_5, pos[1] + height),
                text="\ueddc",
                font="{Segoe Fluent Icons} 7",
                anchor="s",
                fill=oncolor,
                tags=uid,
            )
            sc = self.create_polygon(
                (
                    pos[0] + scale_5,
                    pos[1] + baseheigth,
                    pos[0] + scale_5,
                    pos[1] + height - self.scale_value(20),
                ),
                width=self.scale_value(3,True),
                outline=color,
                tags=uid,
            )
            # 起始和终止位置
            start = pos[1] + baseheigth + scale_5
            end = pos[1] + height - baseheigth - scale_5
            _init_track()
            _refresh_geometry()
            # 绑定组件
            widget.config(yscrollcommand=widget_move)
            widget_view = widget.yview
            widget_viewto = widget.yview_moveto
        elif mode == "x":
            back = self.create_polygon(
                (
                    pos[0] + scale_5,
                    pos[1] + scale_5,
                    pos[0] + height - scale_5,
                    pos[1] + scale_5,
                ),
                width=basewidth+self.scale_value(4),
                outline=bg,
            )
            uid = TinUIString(f"scrollbar-{back}")
            self.itemconfig(back, tags=uid)
            top = self.create_text(
                (pos[0], pos[1] + scale_5),
                text="\uedd9",
                font="{Segoe Fluent Icons} 7",
                anchor="w",
                fill=oncolor,
                tags=uid,
            )
            bottom = self.create_text(
                (pos[0] + height, pos[1] + scale_5),
                text="\uedda",
                font="{Segoe Fluent Icons} 7",
                anchor="e",
                fill=oncolor,
                tags=uid,
            )
            sc = self.create_polygon(
                (
                    pos[0] + basewidth,
                    pos[1] + scale_5,
                    pos[0] + height - self.scale_value(20),
                    pos[1] + scale_5,
                ),
                width=self.scale_value(3,True),
                outline=color,
                tags=uid,
            )
            start = pos[0] + basewidth + scale_5
            end = pos[0] + height - basewidth - scale_5
            _init_track()
            _refresh_geometry()
            widget.config(xscrollcommand=widget_move)
            widget_view = widget.xview
            widget_viewto = widget.xview_moveto
        self.tag_bind(uid, "<Enter>", all_enter)
        self.tag_bind(uid, "<Leave>", all_leave)
        all_leave(None)
        self.tag_bind(sc, "<Button-1>", mousedown)
        self.tag_bind(sc, "<ButtonRelease-1>", mouseup)
        self.tag_bind(sc, "<B1-Motion>", drag)
        # 绑定点击滚动
        self.tag_bind(top, "<Button-1>", topmove)
        self.tag_bind(bottom, "<Button-1>", bottommove)
        self.tag_bind(back, "<Button-1>", backmove)
        # 绑定滚轮事件
        mousewheel_bind = widget.bind("<MouseWheel>", on_mousewheel, True)
        def __cleanup_scroll(_):
            nonlocal anim_id, leave_handle, leave_animation
            try:
                if anim_id:
                    widget.after_cancel(anim_id)
                    anim_id = None
            except:
                pass
            try:
                if leave_handle:
                    self.after_cancel(leave_handle)
                    leave_handle = None
            except:
                pass
            try:
                if leave_animation:
                    self.after_cancel(leave_animation)
                    leave_animation = None
            except:
                pass
            try:
                if mousewheel_bind:
                    widget.unbind("<MouseWheel>", mousewheel_bind)
            except:
                pass
        widget.bind("<Destroy>", __cleanup_scroll, True)
        uid.move = __move
        funcs = FuncList(3)
        funcs.speed = set_speed
        funcs.step = set_step
        funcs.moveto = moveto
        return top, bottom, back, sc, funcs, uid

    def add_listbox(
        self,
        pos: tuple,
        width: int = 200,
        height: int = 200,
        font=None,
        data=("a", "b", "c"),
        fg="#1a1a1a",
        bg="#f2f2f2",
        activefg="#191919",
        activebg="#e9e9e9",
        onfg="#191919",
        onbg="#ececec",
        sel="#b4bbea",
        scrollbg="#f0f0f0",
        scrollcolor="#999999",
        scrollon="#89898b",
        anchor="nw",
        command=None,
    ):  # 绘制列表框
        def repaint_back():
            # 根据文本实际范围确定背景宽度：内容未超出视图时只填充至视图宽度，
            # 避免背景元素超出视图而被误判为需要水平滚动条
            tbbox = box.bbox("textcid")
            if tbbox and tbbox[2] > width:
                right = tbbox[2] + 4
            else:
                right = width
            for v in choices.values():
                bbox = box.coords(v[2])
                box.coords(v[2], 3, bbox[1], right, bbox[3])

        def in_mouse(t):
            if choices[t][-1] == True:  # 已被选中
                return
            box.itemconfig(choices[t][1], fill=activefg)
            box.itemconfig(choices[t][2], fill=activebg)

        def out_mouse(t):
            if choices[t][-1] == True:  # 已被选中
                box.itemconfig(choices[t][1], fill=onfg)
                box.itemconfig(choices[t][2], fill=sel)
            else:
                box.itemconfig(choices[t][1], fill=fg)
                box.itemconfig(choices[t][2], fill=bg)

        def mouse_click(t):
            if choices[t][-1] == True:  # 已被选中
                return
            box.itemconfig(choices[t][1], fill=onfg)
            box.itemconfig(choices[t][2], fill=onbg)

        def sel_it(t):
            nonlocal selected_index
            box.itemconfig(choices[t][1], fill=onfg)
            box.itemconfig(choices[t][2], fill=sel)
            choices[t][-1] = True
            selected_index = all_keys.index(t)
            for i in choices.keys():
                if i == t:
                    continue
                choices[i][-1] = False
                out_mouse(i)
            if command != None:
                name = choices[t][0]
                result = TinUIString(name)
                result.index = selected_index
                command(result)

        def __re_scroll():
            bbox = box.bbox("all")
            if bbox == None:
                bbox = (0, 0, 0, 0)
            if bbox[2] - bbox[0] > width:
                self.itemconfig(cavui, height=height - self.scale_value(8))
                self.itemconfig(vscroll, state="normal")
            else:
                self.itemconfig(cavui, height=height)
                self.itemconfig(vscroll, state="hidden")
            if bbox[3] - bbox[1] > height:
                self.itemconfig(cavui, width=width - self.scale_value(8))
                self.itemconfig(hscroll, state="normal")
            else:
                self.itemconfig(cavui, width=width)
                self.itemconfig(hscroll, state="hidden")
            box.config(scrollregion=bbox)

        def _add(item:str="new item", index:int=-1):  # 添加元素
            nonlocal selected_index
            total = len(all_keys)
            if index < 0 or index >= total: index = total
            # 确定绘制位置的 Y 坐标
            if total == 0 or index == 0:
                # 为空或插入到顶部
                y_start = 5
            elif index == total or index == -1:
                # 追加到末尾：获取最后一项的底部坐标 + 间隔
                index = total
                last_key = all_keys[-1]
                last_bbox = box.bbox(choices[last_key][2])
                y_start = last_bbox[3] + 7 if last_bbox else 5
            else:
                # 插入中间：获取目标位置当前项的 Y 坐标，新项将占据此位置
                target_key = all_keys[index]
                target_text_bbox = box.bbox(choices[target_key][1])
                y_start = target_text_bbox[1] if target_text_bbox else 5
            text = box.create_text((5, y_start), text=item, fill=fg, font=font, anchor="nw", tags=("textcid", "item"))
            bbox = box.bbox(text)
            back = box.create_rectangle(
                (3, bbox[1]-4, bbox[2]+2, bbox[3]+4),
                width=0,
                fill=bg,
                tags=("item",),
            )
            # 更新数据结构
            box.tkraise(text)
            choices[text] = [item, text, back, False]
            all_keys.insert(index, text)
            # 绑定交互
            for item_id in (text, back):
                box.tag_bind(item_id, "<Enter>", lambda _, text=text: in_mouse(text))
                box.tag_bind(item_id, "<Leave>", lambda _, text=text: out_mouse(text))
                box.tag_bind(item_id, "<Button-1>", lambda _, text=text: mouse_click(text))
                box.tag_bind(item_id, "<ButtonRelease-1>", lambda _, text=text: sel_it(text))
            # 非末尾元素下移所有元素
            if index < total:
                # 计算新元素的高度来确定偏移量
                new_back_bbox = box.bbox(back)
                delta = new_back_bbox[3] + 7 - y_start
                # 移动原本在该位置及之后的元素
                endbox = box.bbox('all')
                box.addtag_overlapping("tag_move", 0, y_start, endbox[2], endbox[3])
                box.dtag(text, "tag_move")
                box.dtag(back, "tag_move")
                box.move("tag_move", 0, delta)
                box.dtag("tag_move", "tag_move")
            if selected_index >= index:
                selected_index += 1
            # 更新背景和滚动条
            repaint_back()
            __re_scroll()

        def _delete(index: int = 0):  # 删除元素，默认第一个
            nonlocal selected_index
            total = len(all_keys)
            if index + 1 > total:  # 序数超出总数
                return
            key = all_keys[index]
            bbox = box.bbox(choices[key][2])  # 获取背景尺寸
            item_height = bbox[3] - bbox[1]  # 高度 元素之间差7 "end+7"
            for cid in choices[key][1:3]:
                box.delete(cid)
            if index + 1 != total:  # 往下所有元素上移
                for keyid in all_keys[index + 1 :]:
                    box.move(choices[keyid][1], 0, -item_height - 2)
                    box.move(choices[keyid][2], 0, -item_height - 2)
            del choices[key]
            del all_keys[index]
            if selected_index > index:
                selected_index -= 1
            elif selected_index == index:
                selected_index = -1
            repaint_back()
            __re_scroll()

        def _clear():  # 清空元素
            nonlocal selected_index
            selected_index = -1
            for key in choices.keys():
                for cid in choices[key][1:3]:
                    box.delete(cid)
            choices.clear()
            all_keys.clear()
            self.itemconfig(cavui, height=height)
            self.itemconfig(vscroll, state="hidden")
            self.itemconfig(cavui, width=width)
            self.itemconfig(hscroll, state="hidden")
            box.config(scrollregion=(0, 0, width, height))
        
        def _get_selected(): # 获取选中元素
            if selected_index == -1:
                selected_text = None
            else:
                selected_text = choices[all_keys[selected_index]][0]
            return selected_text, selected_index

        def load_data(datas):  # 导入元素
            for i in datas:
                _add(i)

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                hscroll.move(dx, dy, height)
                vscroll.move(dx, dy, width)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                width2 = x2 - x1 - self.scale_value(9)
                dw = width2 - width
                height2 = y2 - y1 - self.scale_value(9)
                dh = height2 - height
                width = width2
                height = height2
                self.move(hscroll, dw, 0)
                hscroll.move(dx + dw, dy, height)
                self.move(vscroll, 0, dh)
                vscroll.move(dx, dy + dh, width)
                coord = self.coords(allback)
                coord[2] = coord[4] = x2 - self.scale_value(4)
                coord[5] = coord[7] = y2 - self.scale_value(4)
                self.coords(allback, coord)
                self.itemconfig(cavui, width=width, height=height)
                repaint_back()
                __re_scroll()

        def clean(_):
            nonlocal all_keys, choices
            del all_keys
            del choices

        def select(index: int = 0):  # 选中元素，默认第一个
            if index > len(all_keys) - 1:
                return None
            key = all_keys[index]
            sel_it(key)

        font = font or self.__get_font()
        selected_index = -1
        box = BasicTinUI(self, bg=bg, width=width, height=height)  # 显示选择内容
        cavui = self.create_window(pos, window=box, width=width, height=height, anchor="nw")
        uid = TinUIString(f"listbox-{cavui}")
        self.addtag_withtag(uid, cavui)
        hscroll = self.add_scrollbar(
            (pos[0] + width - self.scale_value(8), pos[1]),
            widget=box,
            height=height,
            bg=scrollbg,
            color=scrollcolor,
            oncolor=scrollon,
        )[-1]  # 纵向
        vscroll = self.add_scrollbar(
            (pos[0], pos[1] + height - self.scale_value(8)),
            widget=box,
            height=width,
            direction="x",
            bg=scrollbg,
            color=scrollcolor,
            oncolor=scrollon,
        )[-1]  # 横向
        self.addtag_withtag(uid, hscroll)
        self.addtag_withtag(uid, vscroll)
        x1, y1, x2, y2 = self.bbox(uid)
        allback = self.__ui_polygon(
            ((x1, y1), (x2, y2)), width=self.TINUI_RADIUS_SMALL, outline=bg, fill=bg, tags=uid
        )
        self.lower(allback, cavui)
        # choices不返回，避免编写者直接操作选项
        all_keys = []  # [a-id,b-id,...]
        choices = {}  #'a-id':[a,a_text,a_back,is_sel:bool]
        load_data(data)  # 重复使用元素添加
        box.bind("<Destroy>", clean)
        del x1, y1, x2, y2
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        hscroll.move(dx, dy, height)
        vscroll.move(dx, dy, width)
        del dx, dy
        funcs = FuncList(4)
        funcs.add = _add
        funcs.delete = _delete
        funcs.clear = _clear
        funcs.select = select
        funcs.get = _get_selected
        uid.layout = __layout
        return box, allback, funcs, uid

    def add_listview(
        self,
        pos: tuple,
        width=300,
        height=300,
        linew=80,
        bg="#f3f3f3",
        activebg="#eaeaea",
        oncolor="#3041d8",
        scrobg="#f8f8f8",
        scroc="#999999",
        scrooc="#89898b",
        num=5,
        anchor="nw",
        command=None,
    ):  # 绘制列表视图,function:add_list
        def buttonin(itui):
            tinui = itui[0]
            bbox = tinui.bbox(tinui.background)
            if not bbox:
                # 防止被删除
                back = tinui.__ui_polygon(((4, 4), (width - 8, linew - 5)), bg, bg, 9)
                tinui.background = back
            tinui.lower(tinui.background)
            tinui.itemconfig(tinui.background, fill=activebg, outline=activebg)

        def buttonout(itui):
            if itui not in items:
                return
            if items.index(itui) != nowon:
                tinui = itui[0]
                tinui.itemconfig(tinui.background, fill="", outline="")

        def __slide_to(target):
            # 选中线先收缩到目标中点，再展开到目标位置
            nonlocal slide_id
            if slide_id is not None:
                ui.after_cancel(slide_id)
                slide_id = None
            center = (target[1] + target[3]) / 2
            ui.coords(line, target[0], center, target[2], center)
            start = ui.coords(line)
            frame = 0

            def animate():
                nonlocal slide_id, frame
                frame += 1
                t = min(frame / slide_steps, 1.0)
                ui.coords(line, tuple(s + (e - s) * t for s, e in zip(start, target)))
                if t < 1.0:
                    slide_id = ui.after(slide_interval, animate)
                else:
                    slide_id = None

            animate()

        def click(itui, send=True):
            nonlocal nowon
            if itui not in items:
                # 这种情况发生于点击子元素内的按钮，触发元素删除
                # 而这仍然会触发此click事件，因此需要判断该元素是否被删除
                return
            index = items.index(itui)
            if index == nowon:
                # 选中的就是当前项，不运行选中线动画逻辑
                if command != None and send:
                    command(nowon)
                return
            first = nowon == -1
            if nowon != -1 and nowon <= len(items) - 1:
                tinui = items[nowon][0]
                tinui.itemconfig(tinui.background, fill="", outline="")
            nowon = index
            tinui = itui[0]
            tinui.itemconfig(tinui.background, fill=activebg, outline=activebg)
            target = (
                self.scale_value(1,True),
                index * (linew + self.scale_value(2)) + lineheight,
                self.scale_value(1,True),
                index * (linew + self.scale_value(2)) + lineheight * 2,
            )
            if first:
                ui.coords(line, target)
            else:
                __slide_to(target)
            if command != None and send:
                command(nowon)

        def bindyview(event):
            ui.event_generate("<MouseWheel>", state=event.state, delta=event.delta)

        def clean(_):
            items.clear()

        def _load_item(num, uixml=True):
            for _ in range(num):
                add(uixml, -1)

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                scro[-1].move(dx, dy, height)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                width2 = x2 - x1 - self.scale_value(18)
                dw = width2 - width
                width = width2
                height = y2 - y1 - self.scale_value(16)
                self.move(scroitem, dw, 0)
                scroitem.move(dx + dw, dy, height)
                coord = self.coords(allback)
                coord[2] = coord[4] = x2 - self.scale_value(4)
                coord[5] = coord[7] = y2 - self.scale_value(4)
                self.coords(allback, coord)
                self.itemconfig(view, width=width, height=height)
                for i in items:
                    tinui = i[0]
                    ui.itemconfig(i[-1], width=width - self.scale_value(3))
                    tinui.coords(
                        tinui.background,
                        self.scale_value(4),
                        self.scale_value(4),
                        width - self.scale_value(11),
                        self.scale_value(4),
                        width - self.scale_value(11),
                        linew - self.scale_value(6),
                        self.scale_value(4),
                        linew - self.scale_value(6),
                    )

        def getitems():  # 获取items
            return items

        def getui(index):  # 获取 add_ui uid
            return items[index]

        def delete(index):  # 删除 add_ui uid
            nonlocal endy, nowon, slide_id
            if slide_id is not None:
                # 取消进行中的选中线动画：否则删除后动画会把标识线拉回原位
                ui.after_cancel(slide_id)
                slide_id = None
            if index >= len(items):
                return
            if index == nowon:
                nowon = -1
                ui.moveto(line, self.scale_value(1), -linew)
            elif index < nowon:
                nowon -= 1
                ui.move(line, 0, -linew - self.scale_value(2))
            endy -= linew + self.scale_value(2)
            subui = items[index]
            ui.dtag(subui[-1], "item")
            ui.delete(subui[-1])
            subui[0].destroy()
            del items[index]  # 删除元素
            # 其它UI上移
            if index != len(items):
                for item in items[index:]:
                    ui.move(item[-1], 0, -linew - self.scale_value(2))
            bbox = ui.bbox("item")
            if bbox == None:
                bbox = (0, 0, 0, 0)
            else:
                bbox = list(bbox)
                bbox[0] -= self.scale_value(3,True)
            ui.config(scrollregion=bbox)

        def clear():  # 清空所有元素
            nonlocal endy, nowon, slide_id
            if slide_id is not None:
                # 取消进行中的选中线动画
                ui.after_cancel(slide_id)
                slide_id = None
            num = len(items)
            if num == 0:
                return
            ui.moveto(line, 1, -linew)
            endy = 0
            nowon = -1
            for subui in items:
                ui.dtag(subui[-1], "item")
                ui.delete(subui[-1])
                subui[0].destroy()
            items.clear()
            ui.config(scrollregion=(0, 0, width, height))

        def add(uixml:bool=True, index:int=-1):  # 增加 add_ui uid 到底部，并获取返回值
            nonlocal endy, nowon
            if index >= len(items):
                return None
            if index == -1:
                posy = endy
                item = ui.add_ui((self.scale_value(3), posy), width=width - self.scale_value(3), height=linew, bg=bg, content=uixml)
                items.append(item)
            else:
                posy = endy - (len(items) - index) * (linew + self.scale_value(2))
                item = ui.add_ui((self.scale_value(3), posy), width=width - self.scale_value(3), height=linew, bg=bg, content=uixml)
                items.insert(index, item)
                # 移动下方元素
                for i in range(index + 1, len(items)):
                    ui.move(items[i][-1], 0, linew + self.scale_value(2))
            endy += linew + self.scale_value(2)
            ui.addtag_withtag("item", item[-1])
            if index <= nowon and nowon != -1 and index != -1:
                # 移动选中线
                nowon += 1
                ui.move(line, 0, linew + self.scale_value(2))
            tinui = item[0]
            back = tinui.__ui_polygon(((self.scale_value(4), self.scale_value(4)), (width - self.scale_value(8), linew - self.scale_value(5))), "", "", self.TINUI_RADIUS_SMALL)
            tinui.background = back
            tinui.bind("<Enter>", lambda _, item=item: buttonin(item))
            tinui.bind("<Button-1>", lambda _, item=item: click(item))
            tinui.bind("<Leave>", lambda _, item=item: buttonout(item))
            tinui.bind("<MouseWheel>", bindyview)
            bbox = ui.bbox("item")
            if bbox != None:
                bbox = list(bbox)
                bbox[0] -= self.scale_value(3,True)
            ui.config(scrollregion=bbox)
            return item

        def getsel():  # 获取选中项
            return nowon

        def select(index: int):  # 选中项，不会触发回调函数
            nonlocal nowon
            if index >= len(items) or index < 0 or index == nowon:
                return
            tinui = items[nowon][0]
            tinui.itemconfig(tinui.background, fill="", outline="")
            nowon = index
            tinui = items[nowon][0]
            tinui.itemconfig(tinui.background, fill=activebg, outline=activebg)
            target = (
                self.scale_value(1,True),
                index * (linew + self.scale_value(2)) + lineheight,
                self.scale_value(1,True),
                index * (linew + self.scale_value(2)) + lineheight * 2,
            )
            __slide_to(target)
            rank = (
                index + 0.5 - ui.winfo_height() / (2 * (linew + 2))
            ) / items.__len__()
            ui.yview_moveto(max(0, rank))

        nowon = -1
        slide_id = None  # 选中线动画计时器
        slide_steps = 8  # 动画总帧数
        slide_interval = 12  # 每帧间隔（毫秒）
        ui = BasicTinUI(self, bg=bg)
        ui.set_scale(self.TINUISCALE)
        ui.TINUIFONT = self.TINUIFONT
        ui.TINUIFONTSIZE = self.TINUIFONTSIZE
        view = self.create_window(
            pos, window=ui, height=height, width=width, anchor="nw"
        )
        # self.windows.append(ui)
        uid = TinUIString(f"listview-{view}")
        self.addtag_withtag(uid, view)
        bbox = self.bbox(view)
        pos = list(pos)
        pos[0], pos[1] = bbox[0], bbox[1]
        scro = self.add_scrollbar(
            (pos[0] + width + self.scale_value(3), pos[1]),
            ui,
            height=height,
            bg=scrobg,
            color=scroc,
            oncolor=scrooc,
        )
        scroitem = scro[-1]
        self.addtag_withtag(uid, scro[-1])
        items = []  # 使用列表作为存储类型，以后可能动态修改列表视图元素
        endy = 0
        _load_item(num)  # 载入元素
        lineheight = linew / 3
        line = ui.create_line(
            (self.scale_value(1,True), linew / 3, self.scale_value(1,True), linew * 2 / 3), fill=oncolor, width=self.scale_value(3,True), capstyle="round"
        )
        all_bbox = ui.bbox("all")
        ui.config(scrollregion=(0, 0, all_bbox[2], all_bbox[3]))
        ui.move(line, 0, -linew - height)
        allback = self.add_back((), (view, scro[-1]), fg=bg, bg=bg, linew=self.scale_value(8))
        self.lower(allback, view)
        self.addtag_withtag(uid, allback)
        ui.bind("<Destroy>", clean)
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        scroitem.move(dx, dy, height)
        del dx, dy, bbox
        funcs = FuncList(7)
        funcs.getitems = getitems
        funcs.getui = getui
        funcs.add = add
        funcs.delete = delete
        funcs.clear = clear
        funcs.getsel = getsel
        funcs.select = select
        uid.layout = __layout
        return ui, scro, items, funcs, uid

    def add_ui(
        self,
        pos: tuple,
        width: int = 200,
        height: int = 200,
        bg="white",
        scrollbg="#f0f0f0",
        scrollcolor="#999999",
        scrollon="#89898b",
        scrollbar=False,
        content=True,
        region="man",
        anchor="nw",
    ):  # 绘制BasicTinUI
        def __update():  # 更新宽高
            re_scrollregion()
            ui.after(1000, __update)

        def re_scrollregion():  # 更新滚动范围
            nonlocal show_scrollX, show_scrollY
            bbox = ui.bbox("all")
            if bbox != None:
                w = bbox[2] - bbox[0]
                h = bbox[3] - bbox[1]
                ui.config(scrollregion=bbox)
                if w > width and not show_scrollX:
                    show_scrollX = True
                    self.itemconfig(cavui, height=height)
                elif w <= width and show_scrollX:
                    show_scrollX = False
                    self.itemconfig(cavui, height=height+self.scale_value(13))
                if h > height and not show_scrollY:
                    show_scrollY = True
                    self.itemconfig(cavui, width=width)
                elif h <= height and show_scrollY:
                    show_scrollY = False
                    self.itemconfig(cavui, width=width+self.scale_value(13))
        
        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                if scrollbar:
                    cid1.move(dx, dy, height)
                    cid2.move(dx, dy, width)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                if scrollbar:
                    width2 = x2 - x1 - self.scale_value(12)
                    dw = width2 - width
                    height2 = y2 - y1 - self.scale_value(12)
                    dh = height2 - height
                    width = width2
                    height = height2
                    self.move(cid1, dw, 0)
                    cid1.move(dx + dw, dy, height)
                    self.move(cid2, 0, dh)
                    cid2.move(dx, dy + dh, width)
                    self.itemconfig(cavui, width=width if show_scrollY else width+self.scale_value(13), height=height if show_scrollX else height+self.scale_value(13))
                else:
                    width = x2 - x1
                    height = y2 - y1
                    self.itemconfig(cavui, width=width, height=height)

        ui = BasicTinUI(self, bg=bg)
        ui.set_scale(self.TINUISCALE)
        ui.TINUIFONT = self.TINUIFONT
        ui.TINUIFONTSIZE = self.TINUIFONTSIZE
        cavui = self.create_window(
            pos, window=ui, width=width, height=height, anchor="nw"
        )
        # self.windows.append(ui)
        uid = TinUIString(f"ui-{cavui}")
        self.addtag_withtag(uid, cavui)
        show_scrollX = False
        show_scrollY = False
        if scrollbar:
            bbox = self.bbox(uid)
            cid1 = self.add_scrollbar(
                (bbox[2] + self.scale_value(5), bbox[1]),
                ui,
                bbox[3] - bbox[1],
                bg=scrollbg,
                color=scrollcolor,
                oncolor=scrollon,
            )[-1]
            cid2 = self.add_scrollbar(
                (bbox[0], bbox[3] + self.scale_value(5)),
                ui,
                bbox[2] - bbox[0],
                "x",
                bg=scrollbg,
                color=scrollcolor,
                oncolor=scrollon,
            )[-1]
            self.addtag_withtag(uid, cid1)
            self.addtag_withtag(uid, cid2)
            del bbox
            if region == "auto":  # 自动调节
                __update()
        if content:
            ui_xml = TinUIXml(ui)
            ui.bind("<Destroy>", lambda _: self.__delete_uixml(ui_xml))
        else:
            ui_xml = None
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        if scrollbar:
            cid1.move(dx, dy, height)
            cid2.move(dx, dy, width)
        uid.layout = __layout
        return ui, re_scrollregion, ui_xml, uid

    def add_pipspager(
        self,
        pos: tuple,
        width: int = 200,
        height: int = 200,
        bg="#f3f3f3",
        fg="#898989",
        buttonfg="#8a8a8a",
        buttonbg="#f9f9f9",
        activefg="#5f5f5f",
        activebg="#f9f9f9",
        buttononfg="#5f5f5f",
        buttononbg="#f9f9f9",
        num: int = 2,
        anchor="nw",
    ):  # 绘制翻页视图
        def move_left(event):
            nonlocal nowui
            if nowui == 0:
                pass
            else:
                __dot_in(dotlist[nowui - 1])
                __dot_select(dotlist[nowui - 1])

        def move_right(event):
            nonlocal nowui
            if nowui == len(uilist) - 1:
                pass
            else:
                __dot_in(dotlist[nowui + 1])
                __dot_select(dotlist[nowui + 1])

        def __move_to(number):  # 显示视图
            nonlocal nowui
            oldone = nowui

            def animate(startwidth, times):  # 展开动画
                if mode == "right":
                    self.itemconfig(newui, width=startwidth + inchx)
                    self.move(newui, -inchx, 0)
                else:
                    self.itemconfig(oldui, width=width - startwidth - inchx)
                    self.move(oldui, inchx, 0)
                self.update_idletasks()
                if times < 19:
                    self.after(10, lambda: animate(startwidth + inchx, times + 1))
                else:
                    self.itemconfig(newui, width=width)
                    self.itemconfig(oldui, state="hidden")

            inchx = width / 20  # 翻页动画参数
            newui = uilist[number][0]
            oldui = uilist[oldone][0]
            mode = None
            if number >= nowui:  # 向右翻页
                self.moveto(newui, startx + width, pos[1])
                mode = "right"
            else:  # 向左翻页
                self.moveto(newui, startx, pos[1])
                self.moveto(oldui, startx, pos[1])
                mode = "left"
            self.itemconfig(newui, state="normal")
            animate(0, 0)
            nowui = number  # 新标志

        def move_to(number):
            __dot_in(dotlist[nowui])
            __dot_select(dotlist[nowui])
            __move_to(nowui)

        def __dot_in(dote):
            bar.itemconfig(dote, text="●")

        def __dot_out(dote):
            if dotlist.index(dote) == nowui:
                pass
            else:
                bar.itemconfig(dote, text="•")

        def __dot_select(dote):
            number = dotlist.index(dote)
            if number == nowui:
                pass
            else:
                __move_to(number)
                for i in dotlist:
                    if i == dote:
                        continue
                    else:
                        bar.itemconfig(i, text="•")
                # 修正视图
                bbox = bar.bbox(dote)
                allbbox = bar.bbox("all")  # 全部元素
                rsrate = (bbox[2] + 10) / allbbox[2]  # 需要展示的右边位置
                lsrate = (bbox[0] - 10) / allbbox[2]  # 左边
                if rsrate > 1:
                    rsrate = 1
                if lsrate < 0:
                    lsrate = 0
                nowrate = bar.xview()
                if rsrate > nowrate[1]:
                    bar.xview_moveto(rsrate)
                elif lsrate < nowrate[0]:
                    bar.xview_moveto(lsrate)
                    bar.xview_scroll(-3, "unit")

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height, startx
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                startx += dx
                pos[1] += dy
            else:
                width2 = x2 - x1 - 40
                height2 = y2 - y1 - 16
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                startx = x1 + 22
                pos[1] = y1
                self.itemconfig(barid, width=width2)
                for i in uilist:
                    self.itemconfig(i[0], width=width2, height=height2)
                dh = (height2 - height) / 2
                dw = width2 - width
                self.move(leftbutton, 0, dh)
                self.move(rightbutton, dw, dh)
                self.move(barid, 0, dh * 2)
                width = width2
                height = height2

        pos = list(pos)
        startx = pos[0] + 20  # 按钮与主窗口间隔
        uilist = []  # [(uiid-1,BasicTinUI-1,TinUIXml-1),(uiid-2,BasicTinUI-2,TinUIXml-2),...]
        doty = pos[1] + height + 5  # 控制点的起始纵坐标
        dotlist = []  # [dot1,dot2,...]
        nowui = 0  # 当前显示界面序号
        leftbutton = self.add_button2(
            (startx - 1, pos[1] + width / 2),
            "",
            "\n\uedd9\n",
            font="{Segoe Fluent Icons} 7",
            fg=buttonfg,
            bg=buttonbg,
            line=buttonbg,
            linew=0,
            activefg=activefg,
            activebg=activebg,
            activeline=activebg,
            onbg=buttononbg,
            onfg=buttononfg,
            online=buttononbg,
            command=move_left,
            anchor="e",
        )[-1]
        rightbutton = self.add_button2(
            (startx + width, pos[1] + width / 2),
            "",
            "\n\uedda\n",
            font="{Segoe Fluent Icons} 7",
            fg=buttonfg,
            bg=buttonbg,
            line=buttonbg,
            linew=0,
            activefg=activefg,
            activebg=activebg,
            activeline=activebg,
            onbg=buttononbg,
            onfg=buttononfg,
            online=buttononbg,
            command=move_right,
            anchor="w",
        )[-1]
        uid = TinUIString(f"pipspager-{leftbutton}")
        self.addtag_withtag(uid, leftbutton)
        self.addtag_withtag(uid, rightbutton)
        bar = Canvas(self, bg=bg, highlightthickness=0, relief="flat")  # 导航栏
        barid = self.create_window(
            (startx, doty), window=bar, width=width, height=11, anchor="nw", tags=uid
        )
        # self.windows.append(bar)
        dotx = 3
        for _ in range(0, num):
            ui = BasicTinUI(self, bg=bg)
            ui.TINUIFONT = self.TINUIFONT
            ui.TINUIFONTSIZE = self.TINUIFONTSIZE
            tinuixml = TinUIXml(ui)
            ui.bind(
                "<Destroy>", lambda _, uixml=tinuixml: self.__delete_uixml(uixml)
            )
            uiid = self.create_window(
                (startx, pos[1]),
                window=ui,
                width=width,
                height=height,
                state="hidden",
                anchor="nw",
                tags=uid,
            )
            # self.windows.append(ui)
            uilist.append((uiid, ui, tinuixml))
            dot = bar.create_text(
                (dotx + 2, 5.5),
                text="•",
                fill=fg,
                font=("微软雅黑", 8),
                anchor="center",
            )
            dotlist.append(dot)
            dotx += 15
            bar.tag_bind(dot, "<Enter>", lambda _, dote=dot: __dot_in(dote))
            bar.tag_bind(dot, "<Leave>", lambda _, dote=dot: __dot_out(dote))
            bar.tag_bind(dot, "<Button-1>", lambda _, dote=dot: __dot_select(dote))
        self.itemconfig(uilist[nowui][0], state="normal")
        self.lift(uilist[nowui][0])
        bar.config(scrollregion=bar.bbox("all"))
        del doty, dotx
        dx, _ = self.__auto_anchor(uid, pos, anchor)
        startx += dx
        del dx
        uid.layout = __layout
        return uilist, dotlist, move_to, uid

    def add_notebook(
        self,
        pos: tuple,
        width: int = 400,
        height: int = 400,
        color="#f3f3f3",
        fg="#5d5d5d",
        bg="#f3f3f3",
        activefg="#595959",
        activebg="#e9e9e9",
        onfg="#1a1a1a",
        onbg="#f9f9f9",
        scrollbg="#f0f0f0",
        scrollcolor="#999999",
        scrollon="#89898b",
        anchor="nw",
        buttonfg="#8a8a8a",
        buttonbg="#f9f9f9",
        buttonactivefg="#5f5f5f",
        buttonactivebg="#f9f9f9",
        buttononfg="#5f5f5f",
        buttononbg="#f9f9f9",
    ):  # 绘制标签栏视图
        def __onenter(flag):
            if flag == nowpage:
                return
            t, c, b = tbdict[flag]
            tbu.itemconfig(t, fill=activefg)
            tbu.itemconfig(c, fill=activefg)
            tbu.itemconfig(b, fill=activebg, outline=activebg)

        def __onleave(flag):
            if flag == nowpage:
                return
            t, c, b = tbdict[flag]
            tbu.itemconfig(t, fill=fg)
            tbu.itemconfig(c, fill=fg)
            tbu.itemconfig(b, fill=bg, outline=bg)

        def __onclick(flag):
            if flag == nowpage:
                return
            t, c, b = tbdict[flag]
            tbu.itemconfig(t, fill=onfg)
            tbu.itemconfig(c, fill=onfg)
            tbu.itemconfig(b, fill=onbg, outline=onbg)

        def __onnpin(_):
            tbu.itemconfig(newpageback, fill=activebg, outline=activebg)

        def __onnpleave(_):
            tbu.itemconfig(newpageback, fill=bg, outline=bg)

        def __onnpclick(_):
            if newfunction != None:
                newfunction()

        tabpad = self.scale_value(4)
        tabgap = self.scale_value(3)
        halfstroke = self.TINUI_RADIUS_SMALL / 2
        newpad = self.scale_value(2)

        def __scroll_page(sign):
            first, last = tbu.xview()
            distance = last - first
            if distance <= 0:
                return
            scrofuncs.moveto(first + sign * distance)

        def __update_tabbar():
            nonlocal tabwidth, scrox
            bbox = tbu.bbox("all")
            if bbox == None:
                content = 0
            else:
                content = bbox[2] - bbox[0]
            over = content > width
            newwidth = width
            if over:
                newwidth = max(width - btnarea * 2, self.scale_value(40))
            if newwidth != tabwidth:
                tabwidth = newwidth
                self.itemconfig(tbuid, width=tabwidth)
            newx = tabx0 + (btnarea if over else 0)
            self.coords(tbuid, newx, taby)
            if over:
                self.itemconfig(leftbutton, state="normal")
                self.itemconfig(rightbutton, state="normal")
                self.__auto_anchor(
                    leftbutton, (tabx0 + btnwidth, tabcentery), "e"
                )
                self.__auto_anchor(
                    rightbutton, (tabx0 + width - btnwidth, tabcentery), "w"
                )
            else:
                self.itemconfig(leftbutton, state="hidden")
                self.itemconfig(rightbutton, state="hidden")
            newscrox = newx + self.scale_value(4)
            scroitem.move(newscrox - scrox, 0, tabwidth - self.scale_value(8))
            scrox = newscrox
            if bbox != None:
                tbu.config(scrollregion=bbox)

        def addpage(
            title: str, flag=None, scrollbar: bool = False, cancancel: bool = True
        ):  # 创建页面
            nonlocal npx
            if len(flaglist) == 0:
                endx = tabpad + self.scale_value(3)
            else:
                lastcoord = tbu.coords(tbdict[flaglist[-1]][2])
                endx = round(lastcoord[2] + halfstroke) + tabgap + tabpad
            titleu = tbu.create_text(
                (endx, self.scale_value(6)), text=title, fill=fg, font=font, anchor="nw", tags=labeluid
            )  # 标题
            tbubbox = tbu.bbox(titleu)
            cby = (tbubbox[1] + tbubbox[3]) // 2
            cbx = tbubbox[2] + self.scale_value(10)
            cb = tbu.create_text(
                (cbx, cby),
                text="\ue8bb",
                font="{Segoe Fluent Icons} 7",
                fill=fg,
                anchor="w",
                tags=labeluid,
            )  # 页面删除按钮文本
            tbbbox = tbu.bbox(titleu)
            cbbbox = tbu.bbox(cb)
            if cancancel == False:
                tbu.itemconfig(cb, state="hidden")
            left = endx - tabpad + halfstroke
            right = cbbbox[2] + tabpad - halfstroke
            bu = tbu.__ui_polygon(
                ((left, tbbbox[1]), (right, tbbbox[3])),
                fill=bg,
                outline=bg,
                width=self.TINUI_RADIUS_SMALL,
                tags=labeluid,
            )
            tbu.lower(bu)
            # 移动newpageuid
            npxnew = round(right + halfstroke) + tabgap - newpad + halfstroke
            npmovex = npxnew - npx
            tbu.move(newpageuid, npmovex, 0)
            npx = npxnew
            if flag == None:
                flag = "flag" + str(titleu)
            if scrollbar:
                page = TinUI(self, True, bg=self["background"])
                uiid = self.create_window(
                    viewpos,
                    window=page.frame,
                    width=width + self.scale_value(4),
                    height=height - self.scale_value(3),
                    anchor="nw",
                    state="hidden",
                    tags=uid,
                )
                # self.windows.append(page.frame)
            else:
                page = BasicTinUI(self, bg=self["background"])
                uiid = self.create_window(
                    viewpos,
                    window=page,
                    width=width + self.scale_value(4),
                    height=height - self.scale_value(3),
                    anchor="nw",
                    state="hidden",
                    tags=uid,
                )
                # self.windows.append(page)
            page.TINUIFONT = self.TINUIFONT
            page.TINUIFONTSIZE = self.TINUIFONTSIZE
            page.set_scale(self.TINUISCALE)
            uixml = TinUIXml(page)
            page.bind("<Destroy>", lambda _: self.__delete_uixml(uixml))
            __update_tabbar()
            vdict[flag] = (page, uixml, uiid)
            tbdict[flag] = (titleu, cb, bu)
            flaglist.append(flag)
            for item_id in (titleu, cb, bu):
                tbu.tag_bind(item_id, "<Enter>", lambda _, f=flag: __onenter(f))
                tbu.tag_bind(item_id, "<Leave>", lambda _, f=flag: __onleave(f))
            tbu.tag_bind(titleu, "<Button-1>", lambda _: showpage(flag))
            tbu.tag_bind(bu, "<Button-1>", lambda _: showpage(flag))
            tbu.tag_bind(cb, "<Button-1>", lambda _: deletepage(flag))
            return flag

        def showpage(flag):  # 显示页面
            nonlocal nowpage
            mp = nowpage  # 中间逻辑变量
            if nowpage != "":
                self.itemconfig(vdict[nowpage][2], state="hidden")
                nowpage = flag
                __onleave(mp)
                nowpage = mp
            self.itemconfig(vdict[flag][2], state="normal")
            __onclick(flag)
            nowpage = flag

        def deletepage(flag):  # 删除页面
            nonlocal nowpage, npx
            tcoord = tbu.coords(tbdict[flag][0])
            coord = tbu.coords(tbdict[flag][2])
            w = round(coord[2] + halfstroke) + tabgap + tabpad - tcoord[0]
            for i in tbdict[flag]:
                tbu.delete(i)
            self.delete(vdict[flag][2])
            vdict[flag][0].destroy()
            index = flaglist.index(flag)
            if index + 1 != len(tbdict):
                for i in flaglist[index + 1 :]:
                    for iid in tbdict[i]:
                        tbu.move(iid, -w, 0)
            # 移动newpageuid
            tbu.move(newpageuid, -w, 0)
            npx -= w  # 调整当前位置
            # ---
            if flag == nowpage:
                if len(tbdict) == 1:
                    nowpage = ""
                elif index + 1 < len(tbdict):
                    showpage(flaglist[index + 1])
                    nowpage = flaglist[index + 1]
                elif index + 1 == len(tbdict):
                    showpage(flaglist[index - 1])
                    nowpage = flaglist[index - 1]
            del tbdict[flag]
            del vdict[flag]
            del flaglist[index]
            __update_tabbar()

        def getuis(flag):  # 获取对应窗口
            return vdict[flag]

        def gettitles(flag):  # 获取对应标题
            return tbdict[flag]

        def getvdict():  # 获取元素字典
            return vdict

        def gettbdict():  # 获取标题元素字典
            return tbdict

        def cannew(can=False, newfunc=None):  # 是否响应新界面函数
            nonlocal newfunction
            newfunction = newfunc
            if can:
                tbu.itemconfig(newpageuid, state="normal")
            if not can:
                tbu.itemconfig(newpageuid, state="hidden")
            __update_tabbar()

        def newtitle(flag, title_text=""):  # 重设标题
            nonlocal npx
            newpustate = tbu.itemcget(newpageuid, "state")
            tbu.itemconfig(newpageuid, state="normal")  # 此刻连着新界面按钮一起移动
            title, cb, pyo = tbdict[flag]
            title_bbox = tbu.bbox(title)
            old_title_width = title_bbox[2] - title_bbox[1]  # 原文本宽度
            pyo_bbox = tbu.bbox(pyo)
            tbu.itemconfig(title, text=title_text)  # 修改标题
            title_bbox = tbu.bbox(title)
            tbu.itemconfig(title, text="")
            new_title_width = title_bbox[2] - title_bbox[1]  # 现文本宽度
            movex = new_title_width - old_title_width
            all_bbox = tbu.bbox("all")
            tbu.addtag(
                movename, "overlapping", pyo_bbox[2] + 1, 2, all_bbox[2], all_bbox[3]
            )
            tbu.move(movename, movex, 0)  # 移动其它标题
            tbu.dtag(movename)
            # 调整背景
            pyo_t = tbu.coords(pyo)
            pyo_t[2] += movex
            pyo_t[4] += movex
            tbu.coords(pyo, pyo_t)
            tbu.move(cb, movex, 0)
            tbu.itemconfig(title, text=title_text)  # 修改标题
            tbu.itemconfig(newpageuid, state=newpustate)  # 恢复样式
            npx += movex
            __update_tabbar()

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height, tabx0, taby, tabcentery, scrox
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                width = x2 - x1 - self.scale_value(12)
                height = y2 - y1 - self.scale_value(40)
                self.itemconfig(tbuid, width=width)
                for i in vdict.values():
                    self.itemconfig(i[-1], width=width + self.scale_value(4), height=height)
                coord = self.coords(back)
                coord[2] = coord[4] = x2 - self.scale_value(8)
                coord[5] = coord[7] = y2 - self.scale_value(8)
                self.coords(back, coord)
            tabx0 += dx
            taby += dy
            tabcentery += dy
            scrox += dx
            viewpos[0] += dx
            viewpos[1] += dy
            __update_tabbar()

        tabx0 = pos[0] + self.scale_value(2)
        taby = pos[1] + self.scale_value(2)
        tabheight = self.scale_value(30)
        tabcentery = taby + tabheight / 2
        tabwidth = width
        tbu = BasicTinUI(self, bg=color)
        tbu.TINUIFONT = self.TINUIFONT
        tbu.TINUIFONTSIZE = self.TINUIFONTSIZE
        tbu.set_scale(self.TINUISCALE)
        tbuid = self.create_window(
            (tabx0, taby), window=tbu, width=width, height=tabheight, anchor="nw"
        )
        # self.windows.append(tbu)
        uid = TinUIString(f"notebook-{tbuid}")
        labeluid = "notebooklabel"  # 标签元素名称
        movename = "movetags"  # 更改标题时整体移动的临时名称
        self.addtag_withtag(uid, tbuid)
        scro = self.add_scrollbar(
            (tabx0 + self.scale_value(4), tabcentery),
            tbu,
            height=width - self.scale_value(8),
            direction="x",
            bg=scrollbg,
            color=scrollcolor,
            oncolor=scrollon,
        )
        scroitem = scro[-1]
        scrofuncs = scro[4]
        self.addtag_withtag(uid, scroitem)
        self.itemconfig(scroitem, state="hidden")
        scrox = tabx0 + self.scale_value(4)
        # 新的backpos横纵坐标集向内缩小3单位
        back = self.__ui_polygon(
            ((pos[0] + self.scale_value(8), pos[1] + self.scale_value(6)), (pos[0] + width, taby + tabheight + height - self.scale_value(3))),
            outline=color,
            fill=color,
            width=self.TINUI_RADIUS_LARGE,
            tags=uid,
        )
        self.tkraise(tbuid)
        # 左右翻页按钮（标签内容溢出时才显示）
        leftbutton = self.add_button2(
            (tabx0, tabcentery),
            "",
            " \uedd9 ",
            font="{Segoe Fluent Icons} 8",
            fg=buttonfg,
            bg=buttonbg,
            line=buttonbg,
            linew=0,
            activefg=buttonactivefg,
            activebg=buttonactivebg,
            activeline=buttonactivebg,
            onfg=buttononfg,
            onbg=buttononbg,
            online=buttononbg,
            command=lambda _: __scroll_page(-1),
            anchor="e",
        )[-1]
        rightbutton = self.add_button2(
            (tabx0 + width, tabcentery),
            "",
            " \uedda ",
            font="{Segoe Fluent Icons} 8",
            fg=buttonfg,
            bg=buttonbg,
            line=buttonbg,
            linew=0,
            activefg=buttonactivefg,
            activebg=buttonactivebg,
            activeline=buttonactivebg,
            onfg=buttononfg,
            onbg=buttononbg,
            online=buttononbg,
            command=lambda _: __scroll_page(1),
            anchor="w",
        )[-1]
        self.addtag_withtag(uid, leftbutton)
        self.addtag_withtag(uid, rightbutton)
        btnbbox = self.bbox(leftbutton)
        btnwidth = btnbbox[2] - btnbbox[0]
        btnarea = btnwidth + self.scale_value(4)
        self.itemconfig(leftbutton, state="hidden")
        self.itemconfig(rightbutton, state="hidden")
        self.tkraise(tbuid)
        viewpos = [pos[0] + self.scale_value(2), taby + tabheight + self.scale_value(2)]
        nowpage = ""
        vdict = {}  # ui,uixml,uiid
        tbdict = {}  # title,cb,pyo
        flaglist = []
        font = self.__get_font()
        # 新页面按钮（默认不显示）
        npx = self.scale_value(3)
        newpageuid = f"notebooknew{tbuid}"
        newpagetext = tbu.create_text(
            (npx, self.TINUI_RADIUS_SMALL),
            text="\uf8aa",
            font="{Segoe Fluent Icons} 12",
            fill=fg,
            anchor="nw",
            tags=newpageuid,
        )
        nptbbox = tbu.bbox(newpagetext)
        # newpageback
        newpageback = tbu.__ui_polygon(
            ((nptbbox[0] + self.scale_value(2), nptbbox[1] + self.scale_value(2)), (nptbbox[2] - self.scale_value(2), nptbbox[3] - self.scale_value(2))),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=newpageuid,
        )
        tbu.tkraise(newpagetext)
        tbu.itemconfig(newpageuid, state="hidden")
        newfunction = None  # 触发函数
        tbu.tag_bind(newpagetext, "<Enter>", __onnpin)
        tbu.tag_bind(newpagetext, "<Leave>", __onnpleave)
        tbu.tag_bind(newpagetext, "<Button-1>", __onnpclick)
        __update_tabbar()
        del nptbbox
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        tabx0 += dx
        taby += dy
        tabcentery += dy
        scrox += dx
        viewpos[0] += dx
        viewpos[1] += dy
        del dx, dy
        __update_tabbar()
        # 新页面按钮完成创建
        notebook = TinUINum
        notebook.addpage = addpage
        notebook.showpage = showpage
        notebook.deletepage = deletepage
        notebook.getuis = getuis
        notebook.gettitles = gettitles
        notebook.getvdict = getvdict
        notebook.gettbdict = gettbdict
        notebook.cannew = cannew
        notebook.newtitle = newtitle
        uid.layout = __layout
        return tbu, scro, back, notebook, uid

    def add_notecard(
        self,
        pos: tuple,
        title="note",
        text="note text\nmain content",
        tfg="black",
        tbg="#fbfbfb",
        fg="black",
        bg="#f4f4f4",
        sep="#e5e5e5",
        width=200,
        font=None,
        anchor=None,
    ):  # 绘制便笺
        def mousedown(event):
            nonlocal startx, starty
            startx = self.canvasx(event.x)  # 定义起始横坐标
            starty = self.canvasy(event.y)

        def drag(event):
            nonlocal startx, starty
            nowx = self.canvasx(event.x)
            nowy = self.canvasy(event.y)
            self.move(uid, nowx - startx, nowy - starty)
            startx, starty = nowx, nowy
        font = font or self.__get_font()
        startx, starty = None, None  # 拖动记录点
        toptext = self.create_text(
            (pos[0] + 10, pos[1] + 10),
            text=title,
            font=font,
            fill=tfg,
            width=width,
            anchor="nw",
        )  # 标题
        uid = f"notecard-{toptext}"
        self.addtag_withtag(uid, toptext)
        tx1, ty1, tx2, ty2 = self.bbox(toptext)
        tx2 = max(tx1 + width, tx2)
        topback = self.__ui_polygon(
            ((tx1, ty1), (tx2, ty2)), outline=tbg, fill=tbg, width=17, tags=uid
        )
        content = self.create_text(
            (tx1, ty2 + 18),
            text=text,
            font=font,
            fill=fg,
            width=width,
            anchor="nw",
            tags=uid,
        )  # 便笺内容
        cx1, cy1, cx2, cy2 = self.bbox(content)
        cx2 = max(cx1 + width, cx2)
        contentback = self.__ui_polygon(
            ((cx1, cy1), (cx2, cy2)), outline=bg, fill=bg, width=17, tags=uid
        )
        ax1, ay1, ax2, ay2 = self.bbox(uid)  # 大背景
        self.__ui_polygon(
            ((ax1 + 8, ay1 + 8), (ax2 - 8, ay2 - 8)),
            outline=sep,
            fill=sep,
            width=17,
            tags=uid,
        )
        # 调整元素层级关系
        self.tkraise(topback)
        self.tkraise(toptext)
        self.tkraise(contentback)
        self.tkraise(content)
        # 绑定拖动事件
        for item_id in (topback, toptext):
            self.tag_bind(item_id, "<Button-1>", mousedown)
            self.tag_bind(item_id, "<B1-Motion>", drag)
        return toptext, content, uid

    def add_ratingbar(
        self,
        pos: tuple,
        fg="#585858",
        bg="#f3f3f3",
        onfg="#3041d8",
        onbg="#3041d8",
        size=None,
        num: int = 5,
        linew: int = 10,
        anchor="nw",
        command=None,
    ):  # 绘制评星级控件
        def __onnum(num):
            for i in bars[: num + 1]:
                self.itemconfig(i.fill, fill=onbg)
                self.itemconfig(i.line, fill=onfg)
            if num != len(bars):
                for i in bars[num + 1 :]:
                    self.itemconfig(i.fill, fill=bg)
                    self.itemconfig(i.line, fill=fg)

        def click(barid):
            nonlocal nowon, tempon
            oldone = nowon
            nowon = bars.index(barid)
            if oldone == nowon == 0:  # 只选定一个时，点击取消选择
                tempon = nowon = -1
                leaveback(None)
            else:
                tempon = nowon
            if command != None:
                command(nowon + 1)

        def onin(barid):
            nonlocal tempon
            index = bars.index(barid)
            tempon = index
            __onnum(index)

        def onleave(barid):
            pass

        def leaveback(event):
            nonlocal tempon
            if nowon == -1:
                for i in bars:
                    self.itemconfig(i.fill, fill=bg)
                    self.itemconfig(i.line, fill=fg)
                return
            __onnum(nowon)
            tempon = nowon

        def __ontemp(event):  # 鼠标没有正好点在图标上时
            click(bars[tempon])
            __onnum(tempon)

        def setrate(p: int):
            if p > num:
                p = num
            if p < 1:
                p = 1
            nowon = p - 1
            __onnum(nowon)
            click(bars[nowon])
        size = size or self.TINUIFONTSIZE
        nowon = -1  # 已选定
        tempon = -1  # 待选定
        bars = []
        item_num = 1  # 总数量
        line_num = 1  # 行数量
        pad_5 = self.scale_value(5)
        center_x = pos[0] + pad_5
        center_y = pos[1] + pad_5
        uid = TinUIString(f"ratinbar-{uuid.uuid1().hex}")
        starid = f"{uid}star"
        bbox = None
        for i in range(0, num):
            bar = TinUINum(i)
            bar.fill = self.create_text(
                (center_x, center_y),
                text="\ue735",
                font="{Segoe Fluent Icons} " + str(size),
                anchor="nw",
                fill=bg,
                tags=(uid, starid),
            )
            bar.line = self.create_text(
                (center_x, center_y),
                text="\ue734",
                font="{Segoe Fluent Icons} " + str(size),
                anchor="nw",
                fill=fg,
                tags=(uid, starid),
            )
            bars.append(bar)
            for item_id in (bar.fill, bar.line):
                self.tag_bind(item_id, "<Enter>", lambda _, b=bar: onin(b))
                self.tag_bind(item_id, "<Leave>", lambda _, b=bar: onleave(b))
                self.tag_bind(item_id, "<Button-1>", lambda _, b=bar: click(b))
            if bbox == None:
                bbox = self.bbox(bar.fill)
            if item_num == num:
                break
            if line_num == linew:
                center_x = pos[0] + pad_5
                center_y += pad_5 + (bbox[3] - bbox[1])
                line_num = 1
                continue
            item_num += 1
            line_num += 1
            center_x += pad_5 + (bbox[2] - bbox[0])
        start = list(self.bbox(uid))
        start[0] -= pad_5
        start[1] -= pad_5
        start[2] += pad_5
        start[3] += pad_5
        back = self.__ui_polygon(((start[0], start[1]), (start[2], start[3])), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid)
        outline = self.__ui_polygon(((start[0]-self.scale_value(1), start[1]-self.scale_value(1)), (start[2]+self.scale_value(1), start[3]+self.scale_value(1))), fill=fg, outline=fg, width=self.TINUI_RADIUS_SMALL, tags=uid)
        self.lower(back, starid)
        self.lower(outline, back)
        self.tag_bind(back, "<Leave>", leaveback)
        self.tag_bind(back, "<Button>", __ontemp)
        funcs = FuncList(1)
        funcs.setrate = setrate
        self.__auto_anchor(uid, pos, anchor)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return bars, back, outline, funcs, uid

    def add_radiobox(
        self,
        pos: tuple,
        fontfg="black",
        font=None,
        fg="#8b8b8b",
        bg="#ededed",
        activefg="#898989",
        activebg="#e5e5e5",
        onfg="#3041d8",
        onbg="#ffffff",
        content: tuple = ("1", "", "2"),
        padx=15,
        pady=10,
        anchor="nw",
        command=None,
    ):  # 绘制单选组控件
        def button_in(sel, sign, sback):
            if sel == select:
                return
            self.itemconfig(sign, fill=activefg)
            self.itemconfig(sback, fill=activebg)

        def button_out(sel, sign, sback):
            if sel == select:
                return
            self.itemconfig(sign, fill=fg)
            self.itemconfig(sback, fill=bg)

        def sel_it(sel, sign, sback):
            nonlocal select
            if sel == select:
                return
            old_select = select  # 原先选定项目序号
            select = sel
            if old_select >= 0:  # 恢复原先的单选组
                old_sign_back, old_sign = boxes[old_select][0:2]
                self.itemconfig(old_sign, text="\uecca")  # 字符还原为空心圆
                button_out(None, old_sign, old_sign_back)
                self.update_idletasks()
            self.itemconfig(sign, text="\ueccc", fill=onbg)  # 调整字符为实心小圆
            self.itemconfig(sback, fill=onfg)  # fg,bg对调，因为此时的back作为边框元素
            if command != None:
                textid = boxes[sel][2]
                text = self.itemcget(textid, "text")
                command(text)

        def active():
            # 激活按钮
            count = 0
            for item in boxes:
                if count == select:
                    self.itemconfig(item[0], fill=onfg)
                    self.itemconfig(item[1], fill=onbg)
                else:
                    self.itemconfig(item[0], fill=bg)
                    self.itemconfig(item[1], fill=fg)
                self.itemconfig(item[2], fill=fontfg)
                count += 1
            self.itemconfig(uid, state="normal")

        def disable(fg="#c1c1c1", bg="#f3f3f3"):
            # 禁用按钮
            self.itemconfig(uid, state="disabled")
            count = 0
            for item in boxes:
                if count == select:
                    self.itemconfig(item[0], fill=fg)
                    self.itemconfig(item[1], fill=bg)
                else:
                    self.itemconfig(item[0], fill=bg)
                    self.itemconfig(item[1], fill=fg)
                self.itemconfig(item[2], fill=fg)
                count += 1

        def _select(index):
            # 选定指定项
            back, sign, _, _ = boxes[index]
            sel_it(index, sign, back)
        font = font or self.__get_font()
        padx = self.scale_value(padx)
        pady = self.scale_value(pady)
        # 标识符内部宽度width和边框宽度line
        back_width = self.scale_value(18)
        back_line = self.scale_value(2)  # 16+2*2=20
        boxes = []  # [(sign_back_id,sign_id,text_id,back_id),...]，换行为(None,'\n',None)
        nowx, nowy = pos  # x坐标为左上角插入坐标，y坐标为底部坐标
        uid = TinUIString(f"radiobox-{uuid.uuid1().hex}")
        select = -1  # 当前选定
        count = -1
        t_bbox = None
        _font = tkfont.Font(font=font)
        size = str(_font.cget("size"))
        for i in content:
            count += 1  # 计数
            if i == "":
                if t_bbox == None:  # 没有底部坐标数据
                    nowy += pady
                else:
                    nowy = t_bbox[3] + pady
                nowx = pos[0]
                boxes.append((None, "\n", None))
                continue
            x1 = nowx + back_line
            x2 = nowx + back_line + back_width
            sign_back = self.create_text(
                (x1 - 1, nowy),
                text="\uf127",
                font="{Segoe Fluent Icons} " + size,
                anchor="w",
                fill=bg,
                tags=uid,
            )
            sign = self.create_text(
                (x1 - 1, nowy),
                text="\uecca",
                font="{Segoe Fluent Icons} " + size,
                anchor="w",
                fill=fg,
                tags=uid,
            )
            text = self.create_text(
                (x2 + 1, nowy), text=i, font=font, fill=fontfg, anchor="w", tags=uid
            )
            s_bbox = self.bbox(sign)
            t_bbox = self.bbox(text)
            back = self.create_rectangle(
                (s_bbox[0], s_bbox[1], t_bbox[2], t_bbox[3]), width=0, fill="", tags=uid
            )  # 一个虚拟元素，用于判定鼠标位置
            boxes.append((sign_back, sign, text, back))
            self.tag_bind(
                back,
                "<Enter>",
                lambda _, sel=count, sign=sign, sback=sign_back: button_in(
                    sel, sign, sback
                ),
            )
            self.tag_bind(
                back,
                "<Leave>",
                lambda _, sel=count, sign=sign, sback=sign_back: button_out(
                    sel, sign, sback
                ),
            )
            self.tag_bind(
                back,
                "<Button-1>",
                lambda _, sel=count, sign=sign, sback=sign_back: sel_it(
                    sel, sign, sback
                ),
            )
            nowx = t_bbox[2] + padx
        self.__auto_anchor(uid, pos, anchor)
        funcs = FuncList(3)
        funcs.active = active
        funcs.disable = disable
        funcs.select = _select
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return boxes, funcs, uid

    def add_pivot(
        self,
        pos: tuple,
        fg="#959595",bg="",
        activefg="#525252",activecolor="#5969e0",
        onfg="#868686",onbg="",
        content=(("a-title", "tag1"), ("b-title", "tag2"), "", ("c-title", "tag3")),
        font=None,
        padx=10,
        pady=10,
        anchor="nw",
        command=None,
    ):  # 绘制支点标题
        def button_in(text_uid):
            self.itemconfig(text_uid, fill=activefg)

        def button_out(text_uid):
            self.itemconfig(text_uid, fill=fg)

        def button_down(num, text_uid, tagname):
            sel_it(num, text_uid, tagname)
            self.itemconfig(text_uid, fill=onfg)

        def button_up(text_uid):
            self.itemconfig(text_uid, fill=activefg)

        def __slide_to(target):
            nonlocal slide_id
            if slide_id is not None:
                self.after_cancel(slide_id)
                slide_id = None
            center = (target[0] + target[2]) / 2
            self.coords(line, center, target[1], center, target[1])
            start = self.coords(line)
            frame = 0

            def animate():
                nonlocal slide_id, frame
                frame += 1
                t = min(frame / slide_steps, 1.0)
                self.coords(line, tuple(s + (e - s) * t for s, e in zip(start, target)))
                if t < 1.0:
                    slide_id = self.after(slide_interval, animate)
                else:
                    slide_id = None

            animate()

        def sel_it(num, text_uid, tag, send=True):
            nonlocal select
            if text_uid is None:  # 空行不可选定
                return
            if num == select:
                return
            old = select
            select = num
            bbox = self.bbox(text_uid)
            target = (bbox[0], bbox[3] + 2, bbox[2], bbox[3] + 2)
            if old == -1:  # 首次定位直接就位
                self.coords(line, target)
            else:
                __slide_to(target)
            if command != None and send:
                command(tag)

        def _select(index, send=False):
            # 选定指定项
            text_uid = texts[index][2]
            tag = texts[index][1]
            sel_it(index, text_uid, tag, send)
        font = font or self.__get_font(4)
        texts = []  # [(text,tag,text-uid),...]
        count = -1
        select = -1  # 当前选定
        slide_id = None  # 提示线动画计时器
        slide_steps = 8  # 动画总帧数
        slide_interval = 12  # 每帧间隔（毫秒）
        t_bbox = None
        nowx, nowy = pos  # x坐标为左上角插入坐标，y坐标为底部坐标
        uid = TinUIString(f"pivot-{uuid.uuid1().hex}")
        line = self.create_line(
            (pos[0], pos[1], pos[0] + 5, pos[1]),
            fill=activecolor,
            width=self.scale_value(3,True),
            capstyle="round",
            tags=uid,
        )
        for i in content:
            count += 1  # 计数
            if i == "":
                if t_bbox == None:  # 没有底部坐标数据
                    nowy += pady
                else:
                    nowy = t_bbox[3] + pady
                nowx = pos[0]
                texts.append(("\n", "\n", None))
                continue
            text = self.create_text(
                (nowx, nowy), font=font, text=i[0], fill=fg, anchor="nw", tags=uid
            )
            t_bbox = self.bbox(text)
            width = t_bbox[2] - t_bbox[0]
            nowx = nowx + width + padx
            texts.append((i[0], i[1], text))
            self.tag_bind(
                text, "<Enter>", lambda _, tag=text: button_in(tag)
            )
            self.tag_bind(
                text, "<Leave>", lambda _, tag=text: button_out(tag)
            )
            self.tag_bind(
                text,
                "<Button-1>",
                lambda _, num=count, tag=text, tagname=i[1]: button_down(
                    num, tag, tagname
                ),
            )
            self.tag_bind(
                text,
                "<ButtonRelease-1>",
                lambda _, tag=text: button_up(tag),
            )
        self.__auto_anchor(uid, pos, anchor)
        for i in range(len(texts)):
            if texts[i][2] != None:
                sel_it(i, texts[i][2], texts[i][1], False)
                break
        funcs = FuncList(1)
        funcs.select = _select
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return texts, funcs, uid

    def add_button2(
        self,
        pos: tuple,
        text: str,
        icon=None,
        compound="left",
        fg="#1b1b1b",
        bg="#fbfbfb",
        line="#CCCCCC",
        linew=1,
        activefg="#1a1a1a",
        activebg="#f6f6f6",
        activeline="#cccccc",
        onfg="#5d5d5d",
        onbg="#f5f5f5",
        online="#e5e5e5",
        font=None,
        minwidth=0,
        maxwidth=0,
        command=None,
        anchor="nw",
    ):  # 绘制圆角按钮
        def in_button(_):
            nonlocal mouse_in
            mouse_in = True
            self.itemconfig(outline, outline=activeline, fill=activeline)
            self.itemconfig(back, fill=activebg, outline=activebg)
            self.itemconfig(buttonuid, fill=activefg)

        def out_button(_):
            nonlocal mouse_in
            mouse_in = False
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(outline, outline=line, fill=line)
            self.itemconfig(buttonuid, fill=fg)

        def on_click(_):
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(buttonuid, fill=onfg)
            self.itemconfig(outline, outline=online, fill=online)

        def out_click(event):
            if mouse_in:
                in_button(event)
            else:
                out_button(event)
            if command:
                command(event)

        def change_command(new_func):
            nonlocal command
            command = new_func

        def disable(fg="#9d9d9d", bg="#f5f5f5"):
            self.itemconfig(buttonuid, state="disable", fill=fg)
            self.itemconfig(back, state="disable", disabledfill=bg)
            self.itemconfig(outline, state="disable")

        def active():
            self.itemconfig(buttonuid, state="normal")
            self.itemconfig(back, state="normal")
            self.itemconfig(outline, state="normal")
            out_button(None)

        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                self.__auto_anchor(buttonuid, ((x1 + x2) / 2, (y1 + y2) / 2), "center")
                scale_5 = self.scale_value(5)
                scale_4 = self.scale_value(4)
                self.coords(back, x1 + scale_5, y1 + scale_5, x2 - scale_5, y1 + scale_5, x2 - scale_5, y2 - scale_5, x1 + scale_5, y2 - scale_5)
                self.coords(outline, x1 + scale_4, y1 + scale_4, x2 - scale_4, y1 + scale_4, x2 - scale_4, y2 - scale_4, x1 + scale_4, y2 - scale_4)
        font = font or self.__get_font()
        mouse_in = False # 鼠标是否在按钮上
        font = tkfont.Font(font=font)
        button = self.create_text(pos, text=text, fill=fg, font=font)
        uid = TinUIString(f"button2-{button}")
        buttonuid = uid + "button"
        self.itemconfig(button, tags=(uid, buttonuid))
        icon_img = False
        if icon:  # Fluent Icons编码图标
            if os.path.isfile(icon): # 这里要是文件不存在报错，那是开发者的问题
                icon_img = True
                image = PhotoImage(file=icon)
                self.images.append(image)
                icontext = self.create_image(pos,image=image,tags=(uid, buttonuid, f"{uid}icon"))
                self._image_refs[icontext] = image
            else:
                font_size = font.cget(option="size")
                icontext = self.create_text(pos,text=icon,fill=fg,font=f"{{Segoe Fluent Icons}} {font_size}",tags=(uid, buttonuid, f"{uid}icon"))
            iconbbox = self.bbox(icontext)
            if compound == "left":
                textpos = (iconbbox[2] + 3, (iconbbox[3] + iconbbox[1]) / 2)
                self.__auto_anchor(button, textpos, "w")
            elif compound == "right":
                textpos = (iconbbox[0] - 3, (iconbbox[3] + iconbbox[1]) / 2)
                self.__auto_anchor(button, textpos, "e")
            elif compound == "top":
                textpos = ((iconbbox[0] + iconbbox[2]) / 2, iconbbox[3] + 3)
                self.__auto_anchor(button, textpos, "n")
            elif compound == "bottom":
                textpos = ((iconbbox[0] + iconbbox[2]) / 2, iconbbox[1] - 3)
                self.__auto_anchor(button, textpos, "s")
            if text == "":  # 有图标的时候，如果无文本，则隐藏文本元素
                self.delete(button)
                button = None
        x1, y1, x2, y2 = self.bbox(buttonuid)
        linew -= 1
        # 判断宽度的极限，分为最大化和最小化
        nowwidth = x2 - x1
        if 0 < maxwidth <= nowwidth:
            self.itemconfig(button, width=maxwidth)
            bbox = self.bbox(button)
            x1, y1, x2, y2 = bbox[0], bbox[1], bbox[2], bbox[3]
            nowwidth = x2 - x1
            del bbox
        if nowwidth < minwidth:
            dx = minwidth - nowwidth
            x2 += dx / 2
            x1 -= dx / 2
        outline = self.__ui_polygon(
            ((x1 - linew, y1 - linew), (x2 + linew, y2 + linew)),
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
            fill=line,
            outline=line,
        )
        back = self.__ui_polygon(
            ((x1 + 1, y1 + 1), (x2 - 1, y2 - 1)), width=self.TINUI_RADIUS_SMALL, tags=uid, fill=bg, outline=bg
        )
        self.tag_bind(uid, "<Button-1>", on_click)
        self.tag_bind(uid, "<ButtonRelease-1>", out_click)
        self.tag_bind(uid, "<Enter>", in_button)
        self.tag_bind(uid, "<Leave>", out_button)
        self.tkraise(buttonuid)
        if icon_img:
            self.dtag(icontext, buttonuid)
        if text == "":
            self.itemconfig(button, state="hidden")
        self.__auto_anchor(uid, pos, anchor)
        funcs = FuncList(3)
        funcs.change_command = change_command
        funcs.disable = disable
        funcs.active = active
        uid.layout = __layout
        return button, back, outline, funcs, uid

    def add_expander(
        self,
        pos: tuple,
        title="expand content",
        tfg="black",
        tbg="#fbfbfb",
        bg="#f4f4f4",
        sep="#e5e5e5",
        buttonfg="#1b1b1b",
        buttonbg="#fbfbfb",
        buttonline="#fbfbfb",
        activefg="#1a1a1a",
        activebg="#f2f2f2",
        activeline="#f2f2f2",
        onfg="#1a1a1a",
        onbg="#f5f5f5",
        online="#f5f5f5",
        width=200,
        height=200,
        scrollbar=False,
        font=None,
        anchor="nw",
    ):  # 绘制一个可拓展UI
        def do_expand(_):
            nonlocal expand
            expand = not expand
            self.itemconfig(content, state="normal" if expand else "hidden")
            self.itemconfig(button[-1] + "icon", text="\ue70e" if expand else "\ue70d")
            __size_back()
        
        def handle_expand(func):
            nonlocal callback
            callback = func

        def __size_back():  # 调整背景
            bx1, by1, bx2, by2 = self.bbox(contentid)  # 大背景
            bx1 += 8
            by1 += 8
            bx2 -= 8
            by2 -= 8
            self.coords(allback, bx1, by1, bx2, by1, bx2, by2, bx1, by2)
            if callback:
                callback(expand)
        font = font or self.__get_font()
        toptext = self.create_text(
            (pos[0] + 10, pos[1] + 10),
            text=title,
            font=font,
            fill=tfg,
            width=width - 30,
            anchor="nw",
        )  # 标题
        uid = TinUIString(f"expander-{toptext}")
        contentid = f"expander-content-{toptext}"
        self.addtag_withtag(uid, toptext)
        self.addtag_withtag(contentid, toptext)
        tx1, ty1, tx2, ty2 = self.bbox(toptext)
        if tx2 - tx1 < width:  # 判读当前文本宽度
            tx2 = tx1 + width
        topback = self.__ui_polygon(
            ((tx1, ty1), (tx2, ty2)),
            outline=tbg,
            fill=tbg,
            width=17,
            tags=(uid, contentid),
        )  # 标题背景
        font_size = self.__get_text_size(toptext)  # 字体大小
        button = self.add_button2(
            (tx2 + 5, (ty1 + ty2) / 2),
            anchor="e",
            text="",
            icon="\ue70d",
            font="{Segoe Fluent Icons}" + font_size,
            fg=buttonfg,
            bg=buttonbg,
            line=buttonline,
            activeline=activeline,
            activefg=activefg,
            activebg=activebg,
            onfg=onfg,
            onbg=onbg,
            online=online,
            command=do_expand,
        )
        self.addtag_withtag(uid, button[-1])
        self.addtag_withtag(contentid, button[-1])
        if not scrollbar:  # 不使用滚动条，BasicTinUI
            ui = BasicTinUI(self, bg=bg)
            ui.TINUIFONT = self.TINUIFONT
            ui.TINUIFONTSIZE = self.TINUIFONTSIZE
            # self.windows.append(ui)
        elif scrollbar:  # 使用TinUI
            ui = TinUI(self, bg=bg)
            # self.windows.append(ui.frame)
        ux = TinUIXml(ui)
        ui.bind("<Destroy>", lambda _: self.__delete_uixml(ux))
        content = self.create_window(
            (tx1 - 3, ty2 + 10),
            window=ui,
            anchor="nw",
            width=width + 6,
            height=height,
            tags=(uid, contentid),
            state="hidden",
        )  # 便笺内容
        ax1, ay1, ax2, ay2 = self.bbox(uid)  # 大背景
        allback = self.__ui_polygon(
            ((ax1 + 8, ay1 + 8), (ax2 - 8, ay2 - 8)),
            outline=sep,
            fill=sep,
            width=17,
            tags=uid,
        )
        expand = False  # 当前还没有扩展
        callback = None  # 回调函数
        # 调整元素层级关系
        self.tkraise(topback)
        self.tkraise(toptext)
        self.tkraise(button[-1])
        del tx1, ty1, tx2, ty2, font_size, ax1, ay1, ax2, ay2
        self.__auto_anchor(uid, pos, anchor)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        funcs = FuncList(1)
        funcs.on_expand = handle_expand
        return toptext, ui, ux, funcs, uid

    def add_waitframe(
        self, pos: tuple, width=300, height=300, fg="#e0e0e0", bg="#ececee", anchor="nw"
    ):  # 元素等待框
        def __start():
            nonlocal nowx, nowmove, animate
            if wait:
                if nowx >= width:  # 移动到位
                    nowx = 0
                    frame.lower(nowmove)
                    frame.moveto(nowmove, 0, 0)
                    # 切换移动元素，重新调整层级
                    if nowmove == itemfg:
                        nowmove = itembg
                    else:
                        nowmove = itemfg
                frame.move(nowmove, mx, my)
                nowx += mx
                animate = frame.after(25, __start)
            else:
                self.itemconfig(uid, state="hidden")

        def start():
            nonlocal wait
            wait = True
            self.itemconfig(uid, state="normal")
            __start()

        def end():
            nonlocal wait
            wait = False

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal mx, my, width, height
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                flag = False
                if wait:
                    frame.after_cancel(animate)
                    end()
                    flag = True
                width = x2 - x1
                height = y2 - y1
                self.itemconfig(uid, anchor="nw", width=width, height=height)
                self.moveto(uid, x1, y1)
                coord = (0, 0, width, 0, width, height, 0, height)
                frame.coords(itemfg, coord)
                frame.coords(itembg, coord)
                mx = width / 40
                my = height / 40
                if flag:
                    start()

        frame = BasicTinUI(self, width=width, height=height, bg=bg)
        frame.TINUIFONTSIZE = self.TINUIFONTSIZE
        frame.TINUIFONT = self.TINUIFONT
        frameid = self.create_window(
            pos, window=frame, width=width, height=height, anchor=anchor
        )
        # self.windows.append(frame)
        uid = TinUIString(f"waitframe-{frameid}")
        self.addtag_withtag(uid, frameid)
        itemfg = frame.__ui_polygon(
            ((0, 0), (width, height)), outline=fg, fill=fg, width=self.TINUI_RADIUS_LARGE
        )
        itembg = frame.__ui_polygon(
            ((0, 0), (width, height)), outline=bg, fill=bg, width=self.TINUI_RADIUS_LARGE
        )
        frame.move(itemfg, -width, -height)
        mx = width / 40
        my = height / 40
        nowmove = itemfg  # 当前移动元素
        nowx = 0  # 当前移动元素的横向移动量
        wait = False
        animate = None  # 动画ID
        funcs = FuncList(2)
        funcs.start = start
        funcs.end = end
        self.itemconfig(uid, state="hidden")
        uid.layout = __layout
        return frame, itemfg, itembg, funcs, uid

    def add_treeview(
        self,
        pos: tuple,
        fg="#1a1a1a",
        bg="#f3f3f3",
        activefg="#1a1a1a",
        activebg="#eaeaea",
        onfg="#1a1a1a",
        onbg="#ededed",
        selfg="#1a1a1a",
        selbg="#eaeaea",
        oncolor="#3041d8",
        signcolor="#8a8a8a",
        width=200,
        height=300,
        font=None,
        content=(
            ("one", ("1", "2", "3")),
            "two",
            ("three", ("a", ("b", ("b1", "b2", "b3")), "c")),
            "four",
        ),
        anchor="nw",
        command=None,
    ):  # 树状图
        """
        content=(
        a,
        (b,(b1,b2,b3)),
        (c,(c1,(c2,(c2-1,c2-2)),c3)),
        d,
        )
        """

        def buttonin(cid):
            if cid != nowid:
                box.itemconfig(cid, fill=activebg, outline=activebg)
                box.itemconfig(items[cid][0], fill=activefg)

        def buttonout(cid):
            if cid != nowid:
                box.itemconfig(cid, fill=bg, outline=bg)
                box.itemconfig(items[cid][0], fill=fg)

        def buttonup(cid):
            if cid != nowid:
                box.itemconfig(cid, fill=activebg, outline=activebg)
                box.itemconfig(items[cid][0], fill=activefg)
            else:
                box.itemconfig(cid, fill=selbg, outline=selbg)
                box.itemconfig(items[cid][0], fill=selfg)

        def __slide_to(target):
            # 选中线先收缩到目标中点，再展开到目标位置
            nonlocal slide_id
            if slide_id is not None:
                box.after_cancel(slide_id)
                slide_id = None
            center = (target[1] + target[3]) / 2
            box.coords(line, target[0], center, target[2], center)
            start = box.coords(line)
            frame = 0

            def animate():
                nonlocal slide_id, frame
                frame += 1
                t = min(frame / slide_steps, 1.0)
                box.coords(line, tuple(s + (e - s) * t for s, e in zip(start, target)))
                if t < 1.0:
                    slide_id = box.after(slide_interval, animate)
                else:
                    slide_id = None

            animate()

        def click(cid, send=False):
            nonlocal nowid
            if nowid is not None:
                box.itemconfig(nowid, fill=bg, outline=bg)  # 原来的
                box.itemconfig(items[nowid][0], fill=fg)
            box.itemconfig(cid, fill=onbg, outline=onbg)  # 现在的
            box.itemconfig(items[cid][0], fill=onfg)
            nowid = cid  # 互换次序
            posi = box.bbox(nowid)
            if posi is None:
                box.itemconfig(line, state="hidden")
                return
            else:
                box.itemconfig(line, state="normal")
                posi = posi[1]
            target = (self.scale_value(1), posi + linewt, self.scale_value(1), posi + linewb)
            __slide_to(target)
            if command != None and send:
                father_link.clear()
                father_link.append(cid)
                find_father_link(cid)
                command(father_link[::-1])  # [父级, 子1级, 子2级...]

        def find_father_link(cid):  # 获取元素父级关系
            father_id = items[cid][-1]
            while father_id:
                father_link.append(father_id)
                father_id = items[father_id][-1]

        def endy():
            return box.bbox("all")[-1]

        def add_item(padx=5, texts: tuple = (), father_id=None):  # 添加元素
            child_id = []
            for text in texts:
                y = endy() + self.scale_value(3)
                if type(text) == str:  # 单极
                    te = box.create_text(
                        (padx + self.scale_value(15), y),
                        text=text,
                        font=font,
                        fill=fg,
                        tags="item",
                        anchor="nw",
                    )
                    back = box.add_back((), tuple([te]), fg=bg, bg=bg, linew=0)
                    items[back] = (te, back, father_id)
                else:  # 存在子级
                    sign = box.create_text(
                        (padx - self.scale_value(1), y + self.scale_value(3)),
                        text="\ue96e",
                        font=f"{{Segoe Fluent Icons}} {font_size}",
                        fill=signcolor,
                        anchor="nw",
                    )
                    signx=box.bbox(sign)[2]
                    te = box.create_text(
                        (signx, y),
                        text=text[0],
                        font=font,
                        fill=fg,
                        tags="item",
                        anchor="nw",
                    )
                    back = box.add_back((), tuple((sign, te)), fg=bg, bg=bg, linew=0)
                    items[back] = (te, back, sign, father_id)
                    add_item(padx + self.scale_value(15), text[1], back)
                    box.tag_bind(sign,"<Button-1>",lambda _, s=sign, cid=back: close_view(s, cid))
                old_coords = box.coords(back)
                old_coords[0] = old_coords[6] = self.scale_value(6)
                bbox = box.bbox(back)
                if bbox[2] - bbox[0] < width:
                    old_coords[2] = old_coords[4] = width - self.TINUI_RADIUS_SMALL
                box.coords(back, old_coords)
                for item_id in (back, te):
                    box.tag_bind(
                        item_id, "<Enter>", lambda _, _id=back: buttonin(_id)
                    )
                    box.tag_bind(
                        item_id, "<Leave>", lambda _, _id=back: buttonout(_id)
                    )
                    box.tag_bind(
                        item_id, "<Button-1>", lambda _, _id=back: click(_id, True)
                    )
                    box.tag_bind(
                        item_id, "<ButtonRelease-1>", lambda _, _id=back: buttonup(_id)
                    )
                child_id.append(back)
            if father_id:  # 存在父级
                items_dict[father_id] = tuple(child_id)

        def get_cids(cid):
            cids = []
            if cid in items_dict:
                for i in items_dict[cid]:
                    cids.append(i)
                    ccids = get_cids(i)
                    cids += ccids
            return cids

        def _get_last_cuid(cid):
            while cid in items_dict:
                cid = items_dict[cid][-1]
            return cid

        def open_view(sign, cid):  # 展开
            if box.itemcget(sign, "text") == "\ue96e":
                return
            box.tag_bind(sign, "<Button-1>", lambda _: close_view(sign, cid))
            box.itemconfig(sign, text="\ue96e")
            cids = items_dict[cid]
            move = "move" + str(cid)  # 单层管理命名元素
            for i in cids:  # 只展开一层
                for uid in items[i][:-1]:
                    box.addtag_withtag(move, uid)
            box.itemconfig(move, state="normal")
            bbox = box.bbox(move)
            if bbox == None:
                return
            index = tuple(items.keys()).index(_get_last_cuid(cid)) + 1
            __move_index(index, bbox[3]-bbox[1])
            box.dtag(move)
            if nowid:
                bbox = box.bbox(nowid)
            else:
                bbox = None
            if nowid in cids:  # 重新显示标识元素
                click(nowid)
            elif bbox != None:
                click(nowid)  # 单级输出
            checkscroll()

        def close_view(sign, cid):  # 闭合
            if box.itemcget(sign, "text") == "\ue970":
                return
            box.tag_bind(sign, "<Button-1>", lambda _: open_view(sign, cid))
            box.itemconfig(sign, text="\ue970")
            cids = get_cids(cid)
            move = "move" + str(cid)  # 单层管理命名元素
            for i in cids:
                for uid in items[i][:-1]:
                    box.addtag_withtag(move, uid)
                if i in items_dict:
                    close_view(items[i][-2], i)
            bbox = box.bbox(move)
            box.itemconfig(move, state="hidden")
            index = tuple(items.keys()).index(cids[-1]) + 1
            __move_index(index, bbox[1]-bbox[3])
            box.dtag(move)
            if nowid in cids:  # 标识元素控制
                box.itemconfig(line, state="hidden")
            elif nowid is not None:
                click(nowid)  # 重新绘制位置
            checkscroll()
        
        def __move_index(index, moveheight):
            if index != items.__len__():
                for i in tuple(items.keys())[index:]:
                    for uid in items[i][:-1]:
                        box.move(uid, 0, moveheight)

        def clean(_):
            # 销毁对象
            nonlocal father_link, items, items_dict
            del father_link
            del items
            del items_dict

        def checkscroll():
            bbox = box.bbox("all")
            if bbox[2] - bbox[0] <= width:
                self.itemconfig(cavui, height=height)
                self.itemconfig(vscroll, state="hidden")
            else:
                self.itemconfig(cavui, height=height - self.scale_value(8))
                self.itemconfig(vscroll, state="normal")
            if bbox[3] - bbox[1] <= height:
                self.itemconfig(cavui, width=width)
                self.itemconfig(hscroll, state="hidden")
            else:
                self.itemconfig(cavui, width=width - self.scale_value(8))
                self.itemconfig(hscroll, state="normal")
            box.config(scrollregion=bbox)

        def repaintback():
            bbox = box.bbox("item")
            widgetwidth = bbox[2]
            widgetwidth = max(width, widgetwidth) - self.TINUI_RADIUS_SMALL
            for back in items:
                old_coords = box.coords(back)
                old_coords[2] = old_coords[4] = widgetwidth
                box.coords(back, old_coords)

        def __close_all():
            for i in items.values():
                if len(i) == 4 and box.itemcget(i[-2], 'text') == '\ue96e':
                    close_view(i[-2], i[1])
        def __open_all():
            for i in items.values():
                if len(i) == 4 and box.itemcget(i[-2], 'text') == '\ue970':
                    open_view(i[-2], i[1])

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal width, height
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                hscroll.move(dx, dy, height)
                vscroll.move(dx, dy, width)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), "nw")
                width2 = x2 - x1 - self.TINUI_RADIUS_SMALL
                dw = width2 - width
                width = width2
                height2 = y2 - y1 - self.TINUI_RADIUS_SMALL
                dh = height2 - height
                height = height2
                self.move(hscroll, dw, 0)
                hscroll.move(dx + dw, dy, height)
                self.move(vscroll, 0, dh)
                vscroll.move(dx, dy + dh, width)
                coord = self.coords(allback)
                coord[2] = coord[4] = x2 - self.scale_value(4)
                coord[5] = coord[7] = y2 - self.scale_value(4)
                self.coords(allback, coord)
                self.itemconfig(cavui, width=width, height=height)
                repaintback()
                checkscroll()
        font = font or self.__get_font()
        font = tkfont.Font(font=font)
        font_size = font.cget("size")
        nowid = None
        slide_id = None  # 选中线动画计时器
        slide_steps = 8  # 动画总帧数
        slide_interval = 12  # 每帧间隔（毫秒）
        father_link = []  # 用于父级关系
        box = BasicTinUI(self, bg=bg, width=width, height=height)  # 显示选择内容
        box.TINUIFONTSIZE = self.TINUIFONTSIZE
        box.TINUIFONT = self.TINUIFONT
        box.set_scale(self.TINUISCALE)
        box.place(x=12, y=12)
        cavui = self.create_window(
            pos, window=box, width=width, height=height, anchor="nw"
        )
        # self.windows.append(box)
        uid = TinUIString(f"treeview-{cavui}")
        self.addtag_withtag(uid, cavui)
        hscroll = self.add_scrollbar(
            (pos[0] + width - self.scale_value(8), pos[1]),
            widget=box,
            height=height,
            bg=bg,
            color=signcolor,
            oncolor=signcolor,
        )[-1]  # 纵向
        vscroll = self.add_scrollbar(
            (pos[0], pos[1] + height - self.scale_value(8)),
            widget=box,
            height=width,
            direction="x",
            bg=bg,
            color=signcolor,
            oncolor=signcolor,
        )[-1]  # 横向
        self.addtag_withtag(uid, hscroll)
        self.addtag_withtag(uid, vscroll)
        # id为back的uid
        items = {}  # 元素对象{id:(text,back,[sign]),...}
        items_dict = {}  # 链接关系（下一级）{id:(id1,id2,id3,...),id2:(id2-1,id2-2,...),id-new:(...)...}
        box.add_back((0, 0, 0, 0), linew=0)
        add_item(5, content)
        # 重绘宽度
        bbox = box.bbox(tuple(items.keys())[0])  # 第一个元素
        linew = bbox[3] - bbox[1]
        linewt = linew//3
        linewb = linew*2//3
        line = box.create_line(
            (self.scale_value(1), linewt, self.scale_value(1), linewb), fill=oncolor, width=self.scale_value(3,True), capstyle="round"
        )
        x1, y1, x2, y2 = self.bbox(uid)
        allback = self.__ui_polygon(
            ((x1, y1), (x2, y2)), outline=bg, fill=bg, width=self.TINUI_RADIUS_SMALL, tags=uid
        )  # allback
        self.lift(cavui)
        self.lift(hscroll)
        self.lift(vscroll)
        checkscroll()
        box.moveto(line, 0, -linew - height)
        box.itemconfig(line, state="hidden")
        box.bind("<Destroy>", clean)
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        hscroll.move(dx, dy, height)
        vscroll.move(dx, dy, width)
        del bbox, x1, y1, x2, y2, dx, dy, font, font_size
        uid.layout = __layout
        funcs = FuncList(2)
        funcs.close_all = __close_all
        funcs.open_all = __open_all
        return items, items_dict, box, funcs, uid

    def add_passwordbox(
        self,
        pos: tuple,
        width: int,
        fg="#1b1b1b",
        bg="#fbfbfb",
        activefg="#1a1a1a",
        activebg="#f6f6f6",
        onfg="#000000",
        onbg="#ffffff",
        line="#e5e5e5",
        activeline="#e5e5e5",
        insert="#000000",
        font=None,
        outline="#868686",
        onoutline="#3041d8",
        anchor="nw",
        command=None,
    ):  # 绘制密码输入框
        # 参考entry控件
        def if_empty(event):
            if nowstate == "hidden":
                self.tag_bind(
                    funcw,
                    "<Enter>",
                    lambda _: self.itemconfig(funcw, fill=onoutline),
                )
                self.tag_bind(
                    funcw, "<Leave>", lambda _: self.itemconfig(funcw, fill=fg)
                )
                self.tag_bind(funcw, "<Button-1>", showkey)
            elif nowstate == "shown":
                self.tag_bind(
                    funcw,
                    "<Leave>",
                    lambda _: self.itemconfig(funcw, fill=onoutline),
                )
                self.tag_bind(
                    funcw,
                    "<Enter>",
                    lambda _: self.itemconfig(funcw, fill=onoutline),
                )
                self.tag_bind(funcw, "<Button-1>", hidekey)

        def showkey(e):
            nonlocal nowstate
            nowstate = "shown"
            self.itemconfig(funcw, fill=onoutline, text='\uf78d')
            entry.config(show="")
            if_empty(None)

        def hidekey(e):
            nonlocal nowstate
            nowstate = "hidden"
            self.itemconfig(funcw, fill=fg, text='\uED1A')
            entry.config(show="●")
            if_empty(None)

        def focus_in(e):
            self.itemconfig(bottomline, fill=onoutline)
            backpos = self.coords(back)
            backpos[5] -= 1
            backpos[7] -= 1
            self.coords(back, *backpos)
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(outl, fill=activeline, outline=activeline)
            entry.config(background=onbg, foreground=onfg)

        def focus_out(e):
            self.itemconfig(bottomline, fill=outline)
            backpos = self.coords(back)
            backpos[5] += 1
            backpos[7] += 1
            self.coords(back, backpos)
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(outl, fill=line, outline=line)
            entry.config(background=bg, foreground=fg)

        def mouse_enter(e):
            if entry.focus_get() == entry.nametowidget(entry):
                # 已获取焦点
                return
            self.itemconfig(back, fill=activebg, outline=activebg)
            entry.config(background=activebg, foreground=activefg)

        def mouse_leave(e):
            if entry.focus_get() == entry.nametowidget(entry):
                # 已获取焦点
                return
            self.itemconfig(back, fill=bg, outline=bg)
            entry.config(background=bg, foreground=fg)

        def __align(align_anchor):
            # 见entry说明
            ub = self.bbox(uid)
            vb = self.bbox(outl)
            if ub is None or vb is None:
                return
            ex, ey = self.__layout_dict[align_anchor](ub, vb)
            if ex or ey:
                self.move(uid, ex, ey)

        def __layout(x1, y1, x2, y2, expand=False):
            if not expand:
                self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
                __align(anchor)
            else:
                self.itemconfig(funce, width=x2 - x1 - dwidth - self.scale_value(6))
                bbox1 = self.bbox(funce)
                coord = self.coords(outl)
                coord[0] = coord[6] = bbox1[0] + self.scale_value(1)
                coord[2] = coord[4] = bbox1[2] + dwidth - self.scale_value(1)
                self.coords(outl, coord)
                coord = self.coords(back)
                coord[0] = coord[6] = bbox1[0] + self.scale_value(2)
                coord[2] = coord[4] = bbox1[2] + dwidth - self.scale_value(2)
                self.coords(back, coord)
                coordl = self.coords(bottomline)
                coordl[0] = coord[0]
                coordl[2] = coord[2]
                self.coords(bottomline, coordl)
                self.__auto_anchor(
                    entrybutton, (bbox1[2], (bbox1[1] + bbox1[3]) / 2), "w"
                )
                self.__auto_layout(uid, (x1, y1, x2, y2), "center")
                __align("center")

        def entry_bind():
            entry.bind("<FocusIn>", focus_in)
            entry.bind("<FocusOut>", focus_out)
            entry.bind("<Enter>", mouse_enter)
            entry.bind("<Leave>", mouse_leave)

        # ---
        def get_entry():  # 获取文本
            return entry.get()

        def __error(errorline="#c42b1c"):  # 错误样式
            self.itemconfig(bottomline, fill=errorline)

        def __normal():  # 正常样式
            entry["state"] = "normal"
            entry_bind()
            entry.focus_set()
            self.itemconfig(back, outline=onbg, fill=onbg)
            self.itemconfig(bottomline, fill=onoutline)

        def __disable(fg="#9D9D9D", bg="#F5F5F5"):  # 禁用
            entry["state"] = "disable"
            entry.unbind("<FocusIn>")
            entry.unbind("<FocusOut>")
            entry.unbind("<Enter>")
            entry.unbind("<Leave>")
            entry.config(disabledbackground=bg, disabledforeground=fg)
            self.itemconfig(back, fill="#f0f0f0", outline="#f0f0f0")
            self.itemconfig(bottomline, fill=outline)
        font = font or self.__get_font()
        nowstate = "hidden"  #'shown'
        entry = Entry(
            self,
            fg=fg,
            bg=bg,
            font=font,
            relief="flat",
            bd=0,
            highlightthickness=0,
            show="●",
            insertbackground=insert,
            insertwidth=self.scale_value(1),
        )
        entry_bind()
        funce = self.create_window(
            pos, window=entry, width=width, anchor=anchor
        )  # 输入框画布对象
        # self.windows.append(entry)
        uid = TinUIString(f"entry-{funce}")
        entrybutton = f"enrtyb-{funce}"
        self.itemconfig(funce, tags=uid)
        bbox = self.bbox(funce)
        _font = tkfont.Font(font=font)
        font_size = str(_font.cget("size"))
        funcw = self.create_text(
            (bbox[0] + width, (bbox[1] + bbox[3]) / 2),
            text="\uED1A",#对立\uf78d
            fill=fg,
            font="{Segoe Fluent Icons} " + font_size,
            anchor="w",
            tags=(uid, entrybutton),
        )
        bubbox = self.bbox(funcw)
        bottomlinepos = (bbox[0] + self.scale_value(2), bbox[3] - self.scale_value(1), bubbox[2] - self.scale_value(2), bbox[3] - self.scale_value(1))
        bottomline = self.create_line(
            bottomlinepos, fill=outline, width=self.TINUI_RADIUS_SMALL, capstyle="round", tags=uid
        )  # bottomline
        back = self.__ui_polygon(
            ((bbox[0] + self.scale_value(2), bbox[1] + self.scale_value(2)), (bubbox[2] - self.scale_value(2), bbox[3] - self.scale_value(2))),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )  # back
        outl = self.__ui_polygon(
            ((bbox[0] + self.scale_value(1), bbox[1] + self.scale_value(1)), (bubbox[2] - self.scale_value(1), bbox[3] - self.scale_value(1))),
            fill=line,
            outline=line,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )  # out
        self.lower(outl, bottomline)
        bbox1 = self.bbox(entrybutton)
        bbox2 = self.bbox(funce)
        dwidth = bbox1[2] - bbox2[2] + self.scale_value(6)
        del bbox1, bbox2, bubbox, bbox, _font, font_size
        self.tkraise(funcw)
        if_empty(None)
        self.__auto_anchor(uid, pos, anchor)
        __align(anchor)
        funcs = FuncList(4)
        funcs.get = get_entry
        funcs.error = __error
        funcs.normal = __normal
        funcs.disable = __disable
        uid.layout = __layout
        return entry, funcs, uid

    def add_image(
        self,
        pos: tuple,
        width=None,
        height=None,
        state="fill",
        imgfile=None,
        anchor="nw",
    ):  # 绘制静态图片
        # 这个控件是静态gif或者是png图片
        # state::none裁剪操作，fill填充，uniform等比缩放
        state = state.lower()
        if state == "none" and (width != None or height != None):  # 直接左上角裁剪
            image = PhotoImage(file=imgfile, width=width, height=height)
            width, height = None, None
        else:
            image = PhotoImage(file=imgfile)
        self.images.append(image)  # 存储图片，防止被python垃圾回收
        img = self.create_image(pos, anchor="nw", image=self.images[-1])
        self._image_refs[img] = image
        uid = TinUIString(f"image-{img}")
        self.addtag_withtag(uid, img)
        bbox = self.bbox(img)
        rwidth, rheight = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if width != None or height != None:  # 缩放
            # 缩放系数
            xrate = width / rwidth if width != None else 1
            yrate = height / rheight if height != None else 1
            if state == "uniform":  # 等比缩放
                # 取最小值
                if yrate < xrate:
                    xrate = yrate
                else:  # yrate>=xrate
                    yrate = xrate
            key = 10 # 计算精度
            image = PhotoImage.zoom(image, key, key)
            sx = max(1, int(key / xrate))
            sy = max(1, int(key / yrate))
            image = image.subsample(sx, sy)
            self.images[-1] = image
            self._image_refs[img] = image
            self.itemconfig(img, image=self.images[-1])
        self.__auto_anchor(img, pos, anchor)
        del rwidth, rheight, bbox, width, height, state
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return uid

    def add_togglebutton(self,pos:tuple,text:str,fg="#1b1b1b",bg="#fbfbfb",line="#CCCCCC",activefg='#1a1a1a',activebg='#f6f6f6',activeline='#cccccc',onfg="#f3f4fd",onbg="#3041d8",online="#5360de",onactivefg="#e3e3eb",onactivebg="#3c4cda",onactiveline="#626ede",linew=1,font=None,command=None,anchor="nw"): # 绘制状态开关按钮
        # 状态开关按钮当前不再对鼠标进入和离开进行响应
        def out_button(_):
            if state:
                _fg = onfg
                _bg = onbg
                _line = online
            else:
                _fg = fg
                _bg = bg
                _line = line
            self.itemconfig(button, fill=_fg)
            self.itemconfig(back, fill=_bg, outline=_bg)
            self.itemconfig(outline, fill=_line, outline=_line)
        def in_button(_):
            if state:
                _fg = onactivefg
                _bg = onactivebg
                _line = onactiveline
            else:
                _fg = activefg
                _bg = activebg
                _line = activeline
            self.itemconfig(button, fill=_fg)
            self.itemconfig(back, fill=_bg, outline=_bg)
            self.itemconfig(outline, fill=_line, outline=_line)
        def on_click(event):
            if state == False:
                __on()
            else:
                __off()

        def __on():
            nonlocal state
            if state == True:
                command(state)
                return
            state = True
            self.itemconfig(outline, fill=online, outline=online)
            change_color(0, 2)
            if command != None:
                command(state)

        def __off():
            nonlocal state
            if state == False:
                command(state)
                return
            state = False
            self.itemconfig(outline, fill=line, outline=line)
            change_color(0, 1)
            if command != None:
                command(state)

        def change_color(t, change: int):  # 变化颜色
            # change:: 1=>colors, 2=>re_colors
            if t <= 25:
                self.itemconfig(back, fill=colors[1][t], outline=colors[1][t])
                self.itemconfig(button, fill=colors[0][t])
                self.after(5, lambda: change_color(t + 1, change))
            else:
                colors[0].reverse()
                colors[1].reverse()

        def change_command(new_func):
            nonlocal command
            command = new_func

        def disable(fg="#9d9d9d", bg="#f5f5f5"):
            if state == False:  # 区分当前状态进行禁用配色
                self.itemconfig(button, state="disable", fill=fg)
                self.itemconfig(back, state="disable", disabledfill=bg)
            else:
                self.itemconfig(button, state="disable", fill=bg)
                self.itemconfig(back, state="disable", disabledfill=fg)

        def active():
            self.itemconfig(button, state="normal")
            self.itemconfig(back, state="normal")
            out_button(None)

        def __rgb2num(rgb):
            return int(rgb[1:3], 16), int(rgb[3:5], 16), int(rgb[5:], 16)

        def __num2rgb(num):
            co = "#"
            for i in num:
                co += f"{i:02x}"
            return co

        def get_color_change(st, ed):
            colors_list = []
            # 起始和终止颜色，十进制rgb
            a1, a2, a3 = __rgb2num(st)
            b1, b2, b3 = __rgb2num(ed)
            # 两颜色差值
            r, g, b = (b1 - a1), (b2 - a2), (b3 - a3)
            for i in range(26):
                t = i / 25
                new_rgb = (int(a1 + r * t), int(a2 + g * t), int(a3 + b * t))
                # 确保RGB值在0到255之间
                new_rgb = tuple(max(0, min(255, x)) for x in new_rgb)
                colors_list.append(__num2rgb(new_rgb))
            return colors_list
        font = font or self.__get_font()
        scale_1 = self.scale_value(1)
        state = False  # off:False on:True
        colors = []  # 渐变色颜色列表，25个，off->on，[[文本颜色,...],[背景色,...]]
        button = self.create_text(pos, text=text, fill=fg, font=font, anchor="nw")
        uid = TinUIString(f"togglebutton-{button}")
        self.itemconfig(button, tags=uid)
        x1, y1, x2, y2 = self.bbox(button)
        linew -= scale_1
        outline = self.__ui_polygon(
            ((x1 - linew, y1 - linew), (x2 + linew, y2 + linew)),
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
            fill=line,
            outline=line,
        )
        back = self.__ui_polygon(
            ((x1 + scale_1, y1 + scale_1), (x2 - scale_1, y2 - scale_1)), width=self.TINUI_RADIUS_SMALL, tags=uid, fill=bg, outline=bg
        )
        self.tag_bind(uid, "<Button-1>", on_click)
        self.tag_bind(uid, "<Enter>", in_button)
        self.tag_bind(uid, "<Leave>", out_button)
        self.tkraise(button)
        funcs = FuncList(5)
        funcs.change_command = change_command
        funcs.disable = disable
        funcs.active = active
        funcs.on = __on
        funcs.off = __off
        # 处理渐变色
        colors.append(get_color_change(fg, onfg))  # 文本颜色
        colors.append(get_color_change(bg, onbg))  # 背景颜色
        self.__auto_anchor(uid, pos, anchor)
        del x1, y1, x2, y2, linew
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return button, back, outline, funcs, uid

    def add_picker(
        self,
        pos: tuple,
        height=250,
        fg="#1b1b1b",
        bg="#fbfbfb",
        outline="#ececec",
        activefg="#1b1b1b",
        activebg="#f6f6f6",
        onfg="#eaecfb",
        onbg="#3748d9",
        buttonfg="#1a1a1a",
        buttonbg="#f9f9f9",
        buttonactivefg="#1a1a1a",
        buttonactivebg="#f3f3f3",
        buttononfg="#5d5d5d",
        buttononbg="#f5f5f5",
        font=None,
        text=(
            ("year", 60),
            ("season", 100),
        ),
        data=(("2022", "2023", "2024"), ("spring", "summer", "autumn", "winter")),
        tran="",
        anchor="nw",
        command=None,
    ):  # 绘制滚动选值框
        def _mouseenter(_):
            self.itemconfig(back, fill=activebg, outline=activebg)
            for i in texts:
                self.itemconfig(i, fill=activefg)

        def _mouseleave(_):
            self.itemconfig(back, fill=bg, outline=bg)
            for i in texts:
                self.itemconfig(i, fill=fg)

        def set_it(_):  # 确定选择
            results = []  # 结果列表
            for num, ipicker in enumerate(pickerbars):
                if ipicker.newres == "":  # 没有选择
                    picker.withdraw()
                    return
                ipicker.res = ipicker.newres
                tx = texts[num]
                self.itemconfig(tx, text=ipicker.res)
                results.append(ipicker.res)
            picker.withdraw()
            if command != None:
                command(results)

        def cancel(_):  # 取消选择
            for ipicker in pickerbars:
                if ipicker.res == "":
                    pass
            picker.withdraw()
            # 以后或许回考虑元素选择复原，也不一定，或许不更改交互选项更方便

        def pick_in_mouse(e, t):
            box = e.widget
            if box.choices[t][-1] == True:  # 已被选中
                return
            box.itemconfig(box.choices[t][2], fill=buttonactivebg, outline=buttonactivebg)
            box.itemconfig(box.choices[t][1], fill=activefg)

        def pick_out_mouse(e, t):
            box = e.widget
            if box.choices[t][-1] == True:  # 已被选中
                box.itemconfig(box.choices[t][2], fill=onbg, outline=onbg)
                box.itemconfig(box.choices[t][1], fill=onfg)
            else:
                box.itemconfig(box.choices[t][2], fill=bg, outline=bg)
                box.itemconfig(box.choices[t][1], fill=fg)

        def pick_sel_it(e, t):
            box = e.widget
            box.itemconfig(box.choices[t][2], fill=onbg, outline=onbg)
            box.itemconfig(box.choices[t][1], fill=onfg)
            box.choices[t][-1] = True
            box.sel_back = box.choices[t][2]
            for i in box.choices.keys():
                if i == t:
                    continue
                box.choices[i][-1] = False
                pick_out_mouse(e, i)
            box.newres = box.choices[t][0]

        def readyshow():  # 计算显示位置
            allpos = bar.bbox("all")
            # 菜单尺寸
            winw = allpos[2] - allpos[0] + 5
            winh = allpos[3] - allpos[1] + 5
            # 屏幕尺寸
            maxx = self.winfo_screenwidth()
            maxy = self.winfo_screenheight()
            wind.data = (maxx, maxy, winw, winh)

        def show(event):  # 显示的起始位置
            # 选中项目居中
            for pickerbar in pickerbars:
                if not pickerbar.sel_back:
                    continue
                bbox = pickerbar.bbox(pickerbar.sel_back)
                centery = (bbox[1]+bbox[3])/2
                view_centery = pickerbar.winfo_height() / 2
                scroll_region = pickerbar.cget("scrollregion").split()
                scroll_y1, scroll_y2 = int(scroll_region[1]), int(scroll_region[3])
                total_height = scroll_y2 - scroll_y1
                pickerbar.yview_moveto((centery-view_centery)/total_height)
            # 初始位置
            maxx, maxy, winw, winh = wind.data
            bbox = self.bbox(uid)
            scx, scy = event.x_root, event.y_root  # 屏幕坐标
            dx, dy = (
                round(
                    self.canvasx(
                        event.x,
                    )
                    - bbox[0]
                ),
                round(self.canvasy(event.y) - bbox[3]),
            )  # 画布坐标差值
            sx, sy = scx - dx, scy - dy
            if sx + winw > maxx:
                x = sx - winw
            else:
                x = sx
            if sy + winh > maxy:
                y = sy - winh
            else:
                y = sy
            picker.geometry(f"{winw + 15}x{winh + 15}+{x - 3}+{y}")
            picker.attributes("-alpha", 0)
            picker.deiconify()
            it = 0
            for i in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1):
                picker.after(it * 20, lambda alpha=i: __show(alpha))
                it += 1

        def unshow(_):
            picker.withdraw()

        def __show(alpha):
            picker.attributes("-alpha", alpha)
            picker.update_idletasks()
            if alpha == 1:
                picker.focus_set()

        def _loaddata(box:BasicTinUI, items, mw):
            def __set_y_view(event):
                box.yview_scroll(int(-1 * (event.delta / 120)), "units")

            # mw: 元素宽度
            for i in items:
                end = box.bbox("all")
                end = 5 if end == None else end[-1]
                text = box.create_text(
                    (self.scale_value(5), end + self.scale_value(7)),
                    text=i,
                    fill=fg,
                    font=font,
                    anchor="nw",
                    tags="textcid",
                )
                bbox = box.bbox(text)  # 获取文本宽度
                back = box.__ui_polygon(
                    ((self.scale_value(7), bbox[1]), (-self.scale_value(7) + mw, bbox[3])), width=self.TINUI_RADIUS_SMALL, fill=bg, outline=bg
                )
                box.tkraise(text)
                box.choices[text] = [
                    i,
                    text,
                    back,
                    False,
                ]  # 用文本id代表键，避免选项文本重复带来的逻辑错误
                for item_id in (text, back):
                    box.tag_bind(
                        item_id,
                        "<Enter>",
                        lambda event, text=text: pick_in_mouse(event, text),
                    )
                    box.tag_bind(
                        item_id,
                        "<Leave>",
                        lambda event, text=text: pick_out_mouse(event, text),
                    )
                    box.tag_bind(
                        item_id,
                        "<Button-1>",
                        lambda event, text=text: pick_sel_it(event, text),
                    )
            bbox = box.bbox("all")
            box.config(scrollregion=bbox)
            box.bind("<MouseWheel>", __set_y_view)
        font = font or self.__get_font(-2)
        out_line = self.create_polygon(
            (*pos, *pos), fill=outline, outline=outline, width=self.TINUI_RADIUS_SMALL
        )
        uid = TinUIString(f"picker-{out_line}")
        self.addtag_withtag(uid, out_line)
        back = self.create_polygon((*pos, *pos), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid)
        end_x = pos[0] + self.TINUI_RADIUS_SMALL
        y = pos[1] + self.TINUI_RADIUS_SMALL
        texts = []  # 文本元素
        # 测试文本高度
        txtest = self.create_text(pos, text=text[0][0], fill=fg, font=font)
        scale_1 = self.scale_value(1)
        scale_3 = self.scale_value(3)
        bbox = self.bbox(txtest)
        self.delete(txtest)
        uidheight = bbox[3] - bbox[1]
        uidcontent = f"{uid}content"
        for i in text:
            t, w = i  # 文本，宽度
            w = int(self.TINUISCALE*w)
            tx = self.create_text((end_x, y), anchor="w", text=t, fill=fg, font=font, tags=(uid, uidcontent))
            texts.append(tx)
            end_x += w+scale_3
            if text.index(i) + 1 == len(text):  # 最后一个省略分隔符
                _outline = outline
                outline = ""
            self.create_line(
                (end_x - scale_3, pos[1], end_x - scale_3, pos[1] + uidheight),
                fill=outline,
                tags=(uid, uidcontent),
            )
        outline = _outline
        del _outline
        width = end_x - pos[0]  # 窗口宽度
        cds = self.bbox(uidcontent)
        coords = (cds[0], cds[1], cds[2], cds[1], cds[2], cds[3], cds[0], cds[3])
        self.coords(out_line, coords)
        coords = (
            cds[0] + scale_1,
            cds[1] + scale_1,
            cds[2] - scale_1,
            cds[1] + scale_1,
            cds[2] - scale_1,
            cds[3] - scale_1,
            cds[0] + scale_1,
            cds[3] - scale_1,
        )
        self.coords(back, coords)
        self.tag_bind(uid, "<Enter>", _mouseenter)
        self.tag_bind(uid, "<Leave>", _mouseleave)
        self.tag_bind(uid, "<Button-1>", show)
        wind = TinUINum()  # 记录数据
        picker, bar = self.__ui_toplevel(
            width, height, self.__tran_color(tran, outline), unshow
        )
        bar.__ui_polygon(
            ((self.scale_value(13), self.scale_value(13)), (width - self.scale_value(13), height - self.scale_value(11))),
            fill=bg, outline=bg, width=self.TINUI_RADIUS_LARGE
        )
        bar.lower(
            bar.__ui_polygon(
                ((self.scale_value(12), self.scale_value(12)), (width - self.scale_value(12), height - self.scale_value(10))),
                fill=outline,
                outline=outline,
                width=self.TINUI_RADIUS_LARGE,
            )
        )
        __count = 0
        end_x = self.scale_value(8)
        y = self.TINUI_RADIUS_SMALL
        pickerbars = []  # 选择UI列表
        for i in data:
            barw = text[__count][1] * self.TINUISCALE  # 本选择列表元素宽度
            pickbar = BasicTinUI(picker, bg=bg)
            pickbar.place(x=end_x, y=y, width=barw, height=height - self.scale_value(50))
            pickbar.newres = ""  # 待选
            pickbar.res = ""  # 选择结果
            pickbar.sel_back = None # 选中项背景
            # pickbar.all_keys=[]#[a-id,b-id,...]
            pickbar.choices = {}  #'a-id':[a,a_text,a_back,is_sel:bool]
            _loaddata(pickbar, i, barw)
            pickerbars.append(pickbar)
            __count += 1
            end_x += barw + self.scale_value(3)
        # ok button
        okpos = ((self.scale_value(5) + (width - self.scale_value(9)) / 2) / 2, height - self.scale_value(22))
        ok = bar.add_button2(
            okpos,
            text="\ue73e",
            font="{Segoe Fluent Icons} 12",
            fg=buttonfg,
            bg=buttonbg,
            line="",
            activefg=buttonactivefg,
            activebg=buttonactivebg,
            activeline=outline,
            onfg=buttononfg,
            onbg=buttononbg,
            online=buttononbg,
            anchor="center",
            command=set_it,
        )
        bar.coords(
            ok[1],
            (
                self.scale_value(9),
                height - self.scale_value(35),
                (width - self.scale_value(9)) / 2 - self.scale_value(5),
                height - self.scale_value(35),
                (width - self.scale_value(9)) / 2 - self.scale_value(5),
                height - self.scale_value(9),
                self.scale_value(9),
                height - self.scale_value(9),
            ),
        )
        bar.coords(
            ok[2],
            (
                self.scale_value(8),
                height - self.scale_value(34),
                (width - self.scale_value(9)) / 2 - self.scale_value(4),
                height - self.scale_value(34),
                (width - self.scale_value(9)) / 2 - self.scale_value(4),
                height - self.scale_value(8),
                self.scale_value(8),
                height - self.scale_value(8),
            ),
        )
        # cancel button
        nopos = (((width - self.scale_value(9)) / 2 + width - self.scale_value(4)) / 2, height - self.scale_value(22))
        no = bar.add_button2(
            nopos,
            text="\ue711",
            font="{Segoe Fluent Icons} 12",
            fg=buttonfg,
            bg=buttonbg,
            line="",
            activefg=buttonactivefg,
            activebg=buttonactivebg,
            activeline=outline,
            onfg=buttononfg,
            onbg=buttononbg,
            online=buttononbg,
            anchor="center",
            command=cancel,
        )
        bar.coords(
            no[1],
            (
                (width - self.scale_value(9)) / 2 + self.scale_value(5),
                height - self.scale_value(35),
                width - self.scale_value(9),
                height - self.scale_value(35),
                width - self.scale_value(9),
                height - self.scale_value(9),
                (width - self.scale_value(9)) / 2 + self.scale_value(5),
                height - self.scale_value(9),
            ),
        )
        bar.coords(
            no[2],
            (
                (width - self.scale_value(9)) / 2 + self.scale_value(4),
                height - self.scale_value(34),
                width - self.scale_value(8),
                height - self.scale_value(34),
                width - self.scale_value(8),
                height - self.scale_value(8),
                ((width - self.scale_value(9)) / 2 + self.scale_value(4), height - self.scale_value(8)),
            ),
        )
        readyshow()
        del end_x, y, coords, __count, okpos, nopos
        self.__auto_anchor(uid, pos, anchor)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return picker, bar, texts, pickerbars, uid

    def add_menubutton(
        self,
        pos: tuple,
        text: str,
        icon=None,
        side="y",
        fg="#1b1b1b",
        bg="#fbfbfb",
        line="#CCCCCC",
        linew=1,
        activefg="#1a1a1a",
        activebg="#f6f6f6",
        activeline="#cccccc",
        onfg="#5d5d5d",
        onbg="#f5f5f5",
        online="#e5e5e5",
        menuonfg="#191919",
        menuonbg="#f0f0f0",
        menuonline="#f0f0f0",
        font=None,
        cont=(("command", print), "-"),
        widget=True,
        tran="",
        anchor="nw",
    ):  # 绘制按钮展开菜单
        # Segoe Fluent Icons x右侧展开\uE76B \uE76C，y下方展开\uE70D \uE70E，默认y
        def in_button(_):
            self.itemconfig(outline, outline=activeline, fill=activeline)
            self.itemconfig(back, fill=activebg, outline=activebg)
            self.itemconfig(uid + "button", fill=activefg)
        
        def on_click(_):
            if widget:
                self.move(widget_item, 0, self.scale_value(2))

        def out_button(_):
            self.itemconfig(back, fill=bg, outline=bg)
            self.itemconfig(outline, outline=line, fill=line)
            self.itemconfig(uid + "button", fill=fg)

        def unshow(_):  # 重写菜单
            menu.withdraw()
            menu.unbind("<FocusOut>")

        def show(event):  # 显示的起始位置
            # 按钮样式更改
            if widget:
                self.move(widget_item, 0, -self.scale_value(2))
            self.itemconfig(outline, outline=online, fill=online)
            self.itemconfig(back, fill=onbg, outline=onbg)
            self.itemconfig(uid + "button", fill=onfg)
            self.after(500, lambda: out_button(None))
            # 初始位置
            maxx, maxy, winw, winh = menu.wind.data
            sx, sy = event.x_root, event.y_root
            #
            maxx, maxy, winw, winh = menu.wind.data
            bbox = self.bbox(uid)
            scx, scy = event.x_root, event.y_root  # 屏幕坐标
            if side == "y":
                dx, dy = (
                    round(self.canvasx(event.x) - bbox[0]),
                    round(self.canvasy(event.y) - bbox[3]),
                )  # 画布坐标差值
            elif side == "x":
                dx, dy = (
                    round(self.canvasx(event.x) - bbox[2]),
                    round(self.canvasy(event.y) - bbox[1]),
                )  # 画布坐标差值
            sx, sy = scx - dx, scy - dy
            #
            if sx + winw > maxx:
                x = sx - winw - self.scale_value(5)
            else:
                x = sx - self.scale_value(5)
            if sy + winh > maxy:
                y = sy - winh
            else:
                y = sy
            menu.geometry(f"{winw + 10}x{winh + 10}+{x}+{y}")
            menu.attributes("-alpha", 0)
            menu.deiconify()
            it = 0
            for i in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1):
                menu.after(it * 20, lambda alpha=i: __show(alpha))
                it += 1

        def __show(alpha):
            menu.attributes("-alpha", alpha)
            menu.update_idletasks()
            if alpha == 1:
                menu.focus_set()
                menu.bind("<FocusOut>", unshow)

        def disable(fg="#9d9d9d", bg="#f5f5f5"):
            self.itemconfig(uid + "button", state="disable", fill=fg)
            self.itemconfig(back, state="disable", disabledfill=bg)
            self.itemconfig(outline, state="disable")

        def active():
            self.itemconfig(uid + "button", state="normal")
            self.itemconfig(back, state="normal")
            self.itemconfig(outline, state="normal")
            out_button(None)
        font = font or self.__get_font()
        font = tkfont.Font(font=font)
        font_size = font.cget("size")
        button = self.create_text(pos, text=text, fill=fg, font=font, anchor="nw")
        uid = TinUIString(f"menubutton-{button}")
        self.itemconfig(button, tags=(uid, uid + "button"))
        x1, y1, x2, y2 = self.bbox(uid)
        if icon:
            self.create_text(
                (x1 - 5, y1 + (y2 - y1) / 2),
                text=icon,
                fill=fg,
                font=f"{{Segoe Fluent Icons}} {font_size}",
                anchor="e",
                tags=(uid, uid + "button"),
            )
            if text == "":
                self.delete(button)
                button = None
        widget_item = uid + "widget" # 下拉标识的tag
        if side == "y":
            self.create_text(
                (x2 + 5, (y1 + y2) / 2),
                text="\ue70d",
                fill=fg,
                font=f"{{Segoe Fluent Icons}} {font_size}",
                anchor="w",
                tags=(uid, uid + "button", widget_item),
            )
        elif side == "x":
            self.create_text(
                (x2 + 5, (y1 + y2) / 2),
                text="\ue76c",
                fill=fg,
                font=f"{{Segoe Fluent Icons}} {font_size}",
                anchor="w",
                tags=(uid, uid + "button", widget_item),
            )
        if not widget:  # 如果被指定不显示标识符
            self.delete(widget_item)
            self.dtag(widget_item)
        x1, y1, x2, y2 = self.bbox(uid + "button")
        linew -= 1
        outline = self.__ui_polygon(
            ((x1 - linew, y1 - linew), (x2 + linew, y2 + linew)),
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
            fill=line,
            outline=line,
        )
        back = self.__ui_polygon(
            ((x1 + 1, y1 + 1), (x2 - 1, y2 - 1)), width=self.TINUI_RADIUS_SMALL, tags=uid, fill=bg, outline=bg
        )
        # 创建菜单
        menu = self.add_menubar(
            uid,
            "<ButtonRelease-1>",
            font=font,
            fg=fg,
            bg=bg,
            line=line,
            activefg=menuonfg,
            activebg=menuonbg,
            activeline=menuonline,
            onfg=onfg,
            onbg=onbg,
            online=online,
            cont=cont,
            tran=tran,
        )[0]
        self.tag_unbind(uid, "<ButtonRelease-1>")
        # 重新绑定事件
        self.tag_bind(uid, "<Button-1>", on_click)
        self.tag_bind(uid, "<ButtonRelease-1>", show)
        self.tag_bind(uid, "<Enter>", in_button)
        self.tag_bind(uid, "<Leave>", out_button)
        self.tkraise(uid + "button")
        self.__auto_anchor(uid, pos, anchor)
        del x1, y1, x2, y2, linew
        funcs = FuncList(2)
        funcs.disable = disable
        funcs.active = active
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return uid + "button", back, outline, funcs, uid

    def add_barbutton(
        self,
        pos: tuple,
        font=None,
        fg="#636363",
        bg="#f3f3f3",
        line="#f3f3f3",
        linew=0,
        activefg="#191919",
        activebg="#eaeaea",
        activeline="#eaeaea",
        onfg="#5a5a5a",
        onbg="#ededed",
        online="#ededed",
        sepcolor="#e4e4e4",
        content=(
            ("保存", "\ue74e", None),
            ("", "\ue792", None),
            "",
            ("", "\ue74d", None),
        ),
        anchor="nw",
    ):  # 绘制一个工具栏按钮组件
        def new_pos():
            # 获取最新位置
            bbox = self.bbox(buttons_id)
            if bbox:
                return bbox[2] + self.scale_value(5), (bbox[1] + bbox[3]) / 2
            else:
                return pos
        font = font or self.__get_font()
        # 获取字体大小，转化为像素大小
        font = tkfont.Font(font=font)
        pixel = font.metrics("linespace")
        outline = self.create_polygon(*pos, *pos, width=self.TINUI_RADIUS_SMALL, fill=line, outline=line)
        uid = TinUIString(f"barbutton-{outline}")
        self.itemconfig(outline, tags=uid)
        buttons_id = f"{uid}button"
        back = self.create_polygon(*pos, *pos, width=self.TINUI_RADIUS_SMALL, fill=bg, outline=bg, tags=uid)
        # 左侧纵轴线对齐，anchor=w
        buttons = []
        for i in content:
            if i == "":
                position = new_pos()
                sp_pos = (
                    position[0],
                    position[1] - pixel / 2,
                    position[0],
                    position[1] + pixel / 2,
                )
                self.create_line(sp_pos, width=self.scale_value(1), fill=sepcolor, tags=(uid, buttons_id))
                continue
            position = new_pos()
            button = self.add_button2(
                position,
                text=i[0],
                icon=i[1],
                font=font,
                fg=fg,
                bg=bg,
                line=line,
                linew=linew,
                activefg=activefg,
                activebg=activebg,
                activeline=activeline,
                onfg=onfg,
                onbg=onbg,
                online=online,
                anchor="w",
                command=i[2],
            )
            self.addtag_withtag(buttons_id, button[-1])
            self.addtag_withtag(uid, button[-1])
            buttons.append(button)
        bbox = self.bbox(buttons_id)
        bbox = (
            bbox[0] + self.scale_value(1),
            bbox[1] + self.scale_value(1),
            bbox[2] - self.scale_value(1),
            bbox[1] + self.scale_value(1),
            bbox[2] - self.scale_value(1),
            bbox[3] - self.scale_value(1),
            bbox[0] + self.scale_value(1),
            bbox[3] - self.scale_value(1),
        )
        self.coords(back, bbox)
        bbox = (bbox[0], bbox[1], bbox[2], bbox[1], bbox[2], bbox[3], bbox[0], bbox[3])
        self.coords(outline, bbox)
        del bbox
        self.__auto_anchor(uid, pos, anchor)
        uid.layout = lambda x1, y1, x2, y2, expand=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        return outline, back, buttons, uid

    def add_flyout(
        self,
        fid,
        width: int = 250,
        height: int = 150,
        bind="<Button-1>",
        line="#dcdcdc",
        bg="#f9f9f9",
        anchor="n",
        offset: tuple[int, int] = (0, 0),
        pos=None,
    ):  # 绘制一个浮出ui控件
        # 注意，默认布局在fid正上方
        def __load_bbox():
            # 围绕fid进行布局
            bbox = self.bbox(fid)
            if anchor == "nw":
                x = bbox[0] - 4
                y = bbox[1] - 4
                _anchor = "se"
                dxy = (1, 1)
            elif anchor == "n":
                x = (bbox[0] + bbox[2]) / 2
                y = bbox[1] - 4
                _anchor = "s"
                dxy = (0, 1)
            elif anchor == "ne":
                x = bbox[2] + 4
                y = bbox[1] - 4
                _anchor = "sw"
                dxy = (1, 1)
            elif anchor == "e":
                x = bbox[2] + 4
                y = (bbox[1] + bbox[3]) / 2
                _anchor = "w"
                dxy = (1, 0)
            elif anchor == "se":
                x = bbox[2] + 4
                y = bbox[3] + 4
                _anchor = "nw"
                dxy = (1, 1)
            elif anchor == "s":
                x = (bbox[0] + bbox[2]) / 2
                y = bbox[3] + 4
                _anchor = "n"
                dxy = (0, 1)
            elif anchor == "sw":
                x = bbox[0] - 4
                y = bbox[3] + 4
                _anchor = "ne"
                dxy = (1, 1)
            elif anchor == "w":
                x = bbox[0] - 4
                y = (bbox[1] + bbox[3]) / 2
                _anchor = "e"
                dxy = (1, 0)
            else:  # 默认为center
                x = (bbox[0] + bbox[2]) / 2
                y = (bbox[1] + bbox[3]) / 2
                _anchor = "center"
                dxy = (1, 1)
            x += offset[0]
            y += offset[1]
            return x,y,_anchor,dxy
        def show(_):
            self.tag_unbind(fid, bind, show_funcid)  # 避免接下来绑定self <button-1>事件时同步触发
            self.itemconfig(uid, state="normal")
            self.tag_raise(uid)
            motion(None, 1)
            self.after(100, go_to_bind)  # 避免直接触发控件点击事件

        def go_to_bind():
            nonlocal master_hide_funcid
            master_hide_funcid = self.bind("<Button-1>", hide, True)

        def hide(_):
            nonlocal show_funcid
            self.unbind("<Button-1>", master_hide_funcid)
            show_funcid = self.tag_bind(fid, bind, show, True)
            motion(None, -1)

        def motion(_, dis):
            # 展开/收缩动画
            # dxy为动画方向，0为不变，1为变化
            x,y,_anchor,dxy = __load_bbox()
            self.__auto_anchor(uid, (x, y), _anchor)
            if dis == 1:
                # 展开
                _width = width * (1 - dxy[0])
                _height = height * (1 - dxy[1])
                dwidth = width / 20 * dxy[0]
                dheight = height / 20 * dxy[1]
            else:
                # 收缩
                _width = width
                _height = height
                dwidth = -width / 20 * dxy[0]
                dheight = -height / 20 * dxy[1]
            for i in range(20):
                _width += dwidth
                _height += dheight
                ui.after(
                    5 * i,
                    lambda _width=_width, _height=_height, i=i: __motion(
                        _width, _height, (i == 19) + dis
                    ),
                )

        def __motion(_width, _height, dis_state):
            self.itemconfig(uid, width=_width, height=_height)
            ui.update()
            if dis_state == 0:
                # 仅当i=19并且是收缩时有效
                self.itemconfig(uid, state="hidden")

        ui = BasicTinUI(
            self, bg=bg, highlightbackground=line, highlightthickness=1, relief="flat"
        )
        ui.TINUIFONT = self.TINUIFONT
        ui.TINUIFONTSIZE = self.TINUIFONTSIZE
        ui.set_scale(self.TINUISCALE)
        # self.windows.append(ui)
        show_funcid = None
        master_hide_funcid = None
        uixml = TinUIXml(ui)
        ui.bind("<Destroy>", lambda _: self.__delete_uixml(uixml))
        x,y,_anchor,_ = __load_bbox()
        uid = self.create_window(
            x, y, width=width, height=height, window=ui, anchor=_anchor
        )
        self.itemconfig(uid, state="hidden")
        show_funcid = self.tag_bind(fid, bind, show, True)
        return ui, uixml, hide, uid

    def add_breadcrumb(
        self,
        pos: tuple,
        font=None,
        fg="#000000",
        bg="#ffffff",
        activefg="#5c5c5c",
        root="HOME",
        command=None,
        anchor="nw",
    ):
        # 绘制面包屑导航组件
        def click(cid):
            if command == None:
                return
            res = []
            for i in stack:
                res.append(i)
                if i == cid:
                    break
            command(res)

        def in_button(cid):
            self.itemconfig(cid, fill=activefg)

        def out_button(cid):
            self.itemconfig(cid, fill=fg)

        def get():
            # 获取当前路径元素
            return list(stack)

        def add(text):
            # 添加一个路径元素
            nonlocal endx
            sym = self.create_text(
                (endx + 2, center_line),
                text="\ue76c",
                font=segoe_font,
                fill=fg,
                anchor="w",
                tags=(uid, uid_button),
            )
            symstack.append(sym)
            endx = self.bbox(sym)[2]
            t = self.create_text(
                (endx + 2, center_line),
                text=text,
                font=font,
                fill=fg,
                anchor="w",
                tags=(uid, uid_button),
            )
            lt = stack[-1]
            stack.append(t)
            bbox = self.bbox(uid_button)
            self.coords(
                back,
                (
                    bbox[0] + 2,
                    bbox[1] + 2,
                    bbox[2] - 2,
                    bbox[1] + 2,
                    bbox[2] - 2,
                    bbox[3] - 2,
                    bbox[0] + 2,
                    bbox[3] - 2,
                ),
            )
            self.__auto_anchor(uid, pos, anchor)
            endx = self.bbox(t)[2]
            self.tag_bind(lt, "<Button-1>", lambda _: click(lt))
            self.tag_bind(lt, "<Enter>", lambda _: in_button(lt))
            self.tag_bind(lt, "<Leave>", lambda _: out_button(lt))
            return t

        def delete():
            # 删除最后一个路径元素
            nonlocal endx
            if stack.__len__() > 1:
                self.delete(stack.pop())
                self.delete(symstack.pop())
                bbox = self.bbox(uid_button)
                self.coords(
                    back,
                    (
                        bbox[0] + 2,
                        bbox[1] + 2,
                        bbox[2] - 2,
                        bbox[1] + 2,
                        bbox[2] - 2,
                        bbox[3] - 2,
                        bbox[0] + 2,
                        bbox[3] - 2,
                    ),
                )
                self.__auto_anchor(uid, pos, anchor)
                lt = stack[-1]
                endx = self.bbox(lt)[2]
                self.tag_unbind(lt, "<Button-1>")
                self.tag_unbind(lt, "<Enter>")
                self.tag_unbind(lt, "<Leave>")

        def delete_to(cid):
            nonlocal endx
            while stack.__len__() > 1 and stack[-1] != cid:
                self.delete(stack.pop())
                self.delete(symstack.pop())
            bbox = self.bbox(uid_button)
            self.coords(
                back,
                (
                    bbox[0] + 2,
                    bbox[1] + 2,
                    bbox[2] - 2,
                    bbox[1] + 2,
                    bbox[2] - 2,
                    bbox[3] - 2,
                    bbox[0] + 2,
                    bbox[3] - 2,
                ),
            )
            self.__auto_anchor(uid, pos, anchor)
            lt = stack[-1]
            endx = self.bbox(lt)[2]
            self.tag_unbind(lt, "<Button-1>")
            self.tag_unbind(lt, "<Enter>")
            self.tag_unbind(lt, "<Leave>")

        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal endx, center_line
            dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            pos[0] += dx
            pos[1] += dy
            endx += dx
            center_line += dy
        font = font or self.__get_font()
        pos = list(pos)
        root = self.create_text(pos, text=root, font=font, fill=fg, anchor="w")
        font_size = self.__get_text_size(root)
        segoe_font = "{Segoe Fluent Icons} " + font_size
        uid = TinUIString(f"breadcrumb-{root}")
        uid_button = uid + "button"
        self.itemconfig(root, tags=(uid, uid_button))
        bbox = self.bbox(root)
        back = self.__ui_polygon(
            ((bbox[0] + 2, bbox[1] + 2), (bbox[2] - 2, bbox[3] - 2)),
            fill=bg,
            outline=bg,
            width=self.TINUI_RADIUS_SMALL,
            tags=uid,
        )
        self.tkraise(root)
        stack = collections.deque()
        stack.append(root)
        symstack = collections.deque()
        _, dy = self.__auto_anchor(uid, pos, anchor)
        endx = self.bbox(root)[2]
        center_line = pos[1] + dy
        del dy, bbox
        funcs = FuncList(4)
        funcs.get = get
        funcs.add = add
        funcs.delete = delete
        funcs.delete_to = delete_to
        uid.layout = __layout
        return root, back, funcs, uid

    def add_accentbutton(
        self, pos: tuple, text: str, **kwargs
    ):  # 绘制一个突出提示色按钮
        # 用于theme
        return self.add_button2(pos, text, **kwargs)

    def add_warningbutton(
        self, pos: tuple, text: str, **kwargs
    ):  # 绘制一个警告色按钮
         # 用于theme
        return self.add_button2(pos, text, **kwargs)

    def add_toolbutton(self, pos: tuple, text: str, **kwargs):  # 绘制一个扁平工具按钮
        # 用于theme
        return self.add_button2(pos, text, **kwargs)

    def add_segmentbutton(
        self,
        pos: tuple,
        fg="#191919",
        bg="#EDEDED",
        activefg="#181818",
        activebg="#E5E5E5",
        onbg="#FAFAFA",
        line="#E5E5E5",
        sign="#3041d8",
        font=None,
        content=("A", "B", "C"),
        command=None,
        anchor="nw",
    ):  # 绘制一个选项按钮
        def __refresh(num):
            if hovered == num:
                self.itemconfig(buttons[num], fill=activebg, outline=activebg)
                self.itemconfig(texts[num], fill=activefg)
            else:
                self.itemconfig(buttons[num], fill=bg, outline=bg)
                self.itemconfig(texts[num], fill=fg)

        def mouse_in(num, _=None):
            nonlocal hovered
            hovered = num
            __refresh(num)

        def mouse_out(num, _=None):
            nonlocal hovered
            if hovered == num:
                hovered = -1
            __refresh(num)

        def __grow_line(target_line):
            nonlocal grow_id
            if grow_id is not None:
                self.after_cancel(grow_id)
                grow_id = None
            centerx = (target_line[0] + target_line[2]) / 2
            liney = target_line[1]
            frame = 0

            def animate():
                nonlocal grow_id, frame
                frame += 1
                t = min(frame / grow_steps, 1.0)
                self.coords(
                    line,
                    centerx + (target_line[0] - centerx) * t,
                    liney,
                    centerx + (target_line[2] - centerx) * t,
                    liney,
                )
                if t < 1.0:
                    grow_id = self.after(grow_interval, animate)
                else:
                    grow_id = None

            animate()

        def __click(num):
            nonlocal selected
            if num == selected:
                return
            old = selected
            selected = num
            if old == -1: # 首次选中，显示标识框与标识线
                self.itemconfig(button2, state="normal")
                self.itemconfig(line, state="normal")
            cid = texts[num]
            bbox = self.bbox(cid)
            centerx = (bbox[0] + bbox[2]) / 2
            halfwidth = maxwidth / 2
            x1 = centerx - halfwidth
            x2 = centerx + halfwidth
            target = (x1, bbox[1], x2, bbox[1], x2, bbox[3], x1, bbox[3])
            target_line = (
                centerx - maxwidth / 4,
                bbox[3] + 2,
                centerx + maxwidth / 4,
                bbox[3] + 2,
            )
            # 标识框直接显示，标识线从中间一点快速线性变为正常长度
            self.coords(button2, target)
            __grow_line(target_line)
            if old >= 0: # 刷新原选中项的响应背景
                __refresh(old)
            __refresh(num)
            if command:
                command(self.itemcget(cid, "text"))

        def select(num: int):
            __click(num)
        font = font or self.__get_font()
        selected = -1 # 当前选中的选项序号
        hovered = -1 # 当前鼠标响应的选项序号
        grow_id = None # 标识线动画计时器
        grow_steps = 6 # 动画总帧数
        grow_interval = 10 # 每帧间隔（毫秒）
        outline = self.__ui_polygon(((0, 0), (0, 0)), fill=line, outline=line, width=self.TINUI_RADIUS_SMALL)
        uid = TinUIString(f"segmentbutton-{outline}")
        buttonid = f"{uid}-button"
        self.itemconfig(outline, tags=uid)
        back = self.__ui_polygon(
            ((0, 0), (0, 0)), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid
        )
        button2 = self.__ui_polygon(
            ((0, 0), (0, 0)), fill=onbg, outline=onbg, width=self.TINUI_RADIUS_SMALL, tags=uid
        )
        line = self.create_line(
            (0, 0, 0, 0), fill=sign, width=self.scale_value(3,True), tags=uid, capstyle="round", state="hidden"
        )
        self.itemconfig(button2, state="hidden")
        maxwidth = 0
        texts = []
        for i in content:
            text = self.create_text(
                (0, 0), text=i, font=font, fill=fg, anchor="n", tags=(uid, buttonid)
            )
            texts.append(text)
            bbox = self.bbox(text)
            maxwidth = max(maxwidth, bbox[2] - bbox[0])
        endx = maxwidth / 2
        bbox = self.bbox(buttonid)
        buttons = []
        for num, text in enumerate(texts):
            self.coords(text, endx, 0)
            hoverid = f"{uid}-hover-{num}"
            bbox = self.bbox(text)
            hov = self.create_polygon(
                (
                    endx - maxwidth/2 + self.scale_value(2),
                    bbox[1] + self.scale_value(2),
                    endx + maxwidth/2 - self.scale_value(2),
                    bbox[1] + self.scale_value(2),
                    endx + maxwidth/2 - self.scale_value(2),
                    bbox[3] - self.scale_value(2),
                    endx - maxwidth/2 + self.scale_value(2),
                    bbox[3] - self.scale_value(2),
                ),
                fill=bg,
                outline=bg,
                width=self.TINUI_RADIUS_SMALL,
                joinstyle="round",
                tags=(uid, hoverid),
            )
            buttons.append(hov)
            self.tag_lower(hov, button2) # 响应背景位于选中背景之下，选中时不显示
            self.addtag_withtag(hoverid, text) # 文本与响应背景共享交互事件
            self.tag_bind(hoverid, "<Enter>", lambda _, num=num: mouse_in(num))
            self.tag_bind(hoverid, "<Leave>", lambda _, num=num: mouse_out(num))
            self.tag_bind(hoverid, "<Button-1>", lambda _, num=num: __click(num))
            endx += maxwidth + self.scale_value(10)
        self.tag_raise(line)
        bbox = self.bbox(buttonid)
        width = (maxwidth + self.scale_value(10)) * content.__len__() - self.scale_value(10)
        coord = (0, bbox[1], width, bbox[1], width, bbox[3], 0, bbox[3])
        self.coords(back, coord)
        coord = (
            -1,
            bbox[1] - 1,
            width + 1,
            bbox[1] - 1,
            width + 1,
            bbox[3] + 1,
            -1,
            bbox[3] + 1,
        )
        self.coords(outline, coord)
        self.__auto_anchor(uid, pos, anchor)
        del endx, coord, bbox
        uid.layout = lambda x1, y1, x2, y2, _=False: self.__auto_layout(
            uid, (x1, y1, x2, y2), anchor
        )
        funcs = FuncList(1)
        funcs.select = select
        return back, outline, buttons, button2, line, texts, funcs, uid
    
    def add_navigation(
        self,
        pos: tuple,
        minwidth=20,
        maxwidth=150,
        bg='#FFFFFF',
        fg='#1A1A1A',
        activebg='#E9E9E9',
        activefg='#191919',
        onbg='#E9E9E9',
        onfg='#191919',
        oncolor='#0067C0',
        font=None,
        content=(("\uE790","Color"), ("\uE743","Geometry"), ("\uED58","Iconography")), # (icon, title)
        widget=True,
        command=None,
        anchor="nw",
    ): # 绘制一个导航边栏
        def expand_in(_):
            self.itemconfig(topicon, fill=activefg)
            self.itemconfig(topback, fill=activebg, outline=activebg)
        def expand_out(_):
            self.itemconfig(topicon, fill=fg)
            self.itemconfig(topback, fill=bg, outline=bg)
        def expand_click(_):
            nonlocal expanding
            expanding = not expanding
            if expanding:
                for menu in menus:
                    self.itemconfig(menu[1], state="normal")
                    coords = self.coords(menu[2])
                    coords[2] = coords[4] = coords[0]+maxwidth
                    self.coords(menu[2], coords)
            else:
                for menu in menus:
                    self.itemconfig(menu[1], state="hidden")
                    coords = self.coords(menu[2])
                    coords[2] = coords[4] = coords[0]+minwidth
                    self.coords(menu[2], coords)
            if command:
                command(expanding)
        def mouse_in(index):
            if index == nowselect:
                return
            self.itemconfig(menus[index][1], fill=activefg)
            if self.type(menus[index][0]) == 'text':
                self.itemconfig(menus[index][0], fill=activefg)
            self.itemconfig(menus[index][2], fill=activebg, outline=activebg)
        def mouse_out(index):
            if index == nowselect:
                return
            self.itemconfig(menus[index][1], fill=fg)
            if self.type(menus[index][0]) == 'text':
                self.itemconfig(menus[index][0], fill=fg)
            self.itemconfig(menus[index][2], fill=bg, outline=bg)
        def __slide_line(index, target_x, target_top, target_bottom):
            # 先向目标方向延展，快速移动到目标项，再恢复长度
            nonlocal slide_id
            if slide_id is not None: # 取消上一次尚未完成的动画
                self.after_cancel(slide_id)
                slide_id = None
            cur = self.coords(line)
            if len(cur) != 4:
                return
            spacing = font_height + self.scale_value(15)
            cur_top, cur_bottom = cur[1], cur[3]
            half = font_height / 2
            # 以距当前提示线最近的选项为延展基准，兼容动画中途再次切换
            from_index = round(((cur_top + cur_bottom) / 2 - y) / spacing)
            from_index = min(max(from_index, 0), len(menus) - 1)
            # 延展 -> 快速移动 -> 恢复
            if index == from_index: # 同一选项
                return
            elif index > from_index: # 向下：下侧延展到当前项底边，再对齐目标项顶边
                mid1_top = cur_top
                mid1_bottom = max(cur_bottom, y + spacing * from_index + half)
                mid2_top = y + spacing * index - half
                mid2_bottom = mid2_top + mid1_bottom - mid1_top
                keyframes = (
                    (mid1_top, mid1_bottom),
                    (mid2_top, mid2_bottom),
                    (target_top, target_bottom),
                )
            else: # 向上：上侧延展到当前项顶边，再对齐目标项底边
                mid1_bottom = cur_bottom
                mid1_top = min(cur_top, y + spacing * from_index - half)
                mid2_bottom = y + spacing * index + half
                mid2_top = mid2_bottom - mid1_bottom + mid1_top
                keyframes = (
                    (mid1_top, mid1_bottom),
                    (mid2_top, mid2_bottom),
                    (target_top, target_bottom),
                )
            # 预计算每帧坐标
            tbs = []
            prev_top, prev_bottom = cur_top, cur_bottom
            for top, bottom in keyframes:
                for s in range(1, 5):
                    t = s / 4
                    tbs.append((
                        prev_top + (top - prev_top) * t,
                        prev_bottom + (bottom - prev_bottom) * t,
                    ))
                prev_top, prev_bottom = top, bottom
            total = len(tbs)
            start_x = cur[0]
            dx = target_x - start_x
            frames = [
                (start_x + dx * (i + 1) / total, tb[0], start_x + dx * (i + 1) / total, tb[1])
                for i, tb in enumerate(tbs)
            ]
            frame = 0

            def animate():
                nonlocal slide_id, frame
                self.coords(line, frames[frame])
                frame += 1
                if frame < total:
                    slide_id = self.after(slide_interval, animate)
                else:
                    slide_id = None

            animate()

        def navigate(index):
            nonlocal nowselect
            if index == nowselect:
                return
            old_index = nowselect
            nowselect = index
            mouse_out(old_index)
            self.itemconfig(menus[index][1], fill=onfg)
            if self.type(menus[index][0]) == 'text':
                self.itemconfig(menus[index][0], fill=onfg)
            self.itemconfig(menus[index][2], fill=onbg, outline=onbg)
            dest_x = x - self.scale_value(8) + line_offx
            dest_y = y + (font_height+self.scale_value(15))*(index-1/4) + line_offy
            dest_bottom = dest_y + font_height / 2
            if old_index == -1: # 首次选中直接定位，避免从原点滑入
                self.coords(line, dest_x, dest_y, dest_x, dest_bottom)
            else:
                __slide_line(index, dest_x, dest_y, dest_bottom)
            if command:
                command(self.itemcget(menus[index][1], "text"))
        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal x, y
            dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            x += dx
            y += dy
        font = font or self.__get_font(2)
        font = tkfont.Font(font=font)
        font_size = font.cget("size")
        font_height = font.metrics("linespace")
        segoe_font = f"{{Segoe Fluent Icons}} {font_size}"
        segoe_font_width = font.measure("\uE700")
        minwidth = max(minwidth, segoe_font_width)
        menus = [] # (icon, text, back)
        nowselect = -1
        expanding = True # 展开状态
        slide_id = None # 提示线滑动动画计时器
        slide_interval = 20 # 每帧间隔（毫秒）
        topicon = self.create_text(pos, text="\uE700", font=segoe_font, fill=fg, anchor="w")
        uid = TinUIString(f"navigation-{topicon}")
        self.itemconfig(topicon, tags=uid)
        bbox = self.bbox(topicon)
        topback = self.__ui_polygon(
            ((bbox[0], bbox[1]), (bbox[2], bbox[3])), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid
        )
        for item in (topicon, topback):
            self.tag_bind(item, "<Enter>", expand_in)
            self.tag_bind(item, "<Leave>", expand_out)
            self.tag_bind(item, "<Button-1>", expand_click)
        self.lower(topback, topicon)
        line = self.create_line((0, 0, 0, font_height/2), fill=oncolor, width=self.scale_value(3,True), tags=uid, capstyle="round", state="hidden")
        if widget:
            starty = pos[1] + font_height + self.scale_value(15)
        else:
            self.itemconfig(topicon, state="hidden")
            self.itemconfig(topback, state="hidden")
            starty = pos[1]
        x = pos[0]
        cnt = 0
        for i in content:
            if i[0]:
                if len(i[0]) == 1:
                    icon = self.create_text((x, starty), text=i[0], font=segoe_font, fill=fg, anchor="w", tags=uid)
                else:
                    img = PhotoImage(file=i[0])
                    self.images.append(img)
                    icon = self.create_image((x, starty), image=img, anchor="w", tags=uid)
                    self._image_refs[icon] = img
            else:
                icon = self.create_text((x, starty), text=" ", font=segoe_font, fill=fg, anchor="w", tags=uid)
            text = self.create_text((x + segoe_font_width + self.scale_value(8), starty), text=i[1], font=font, fill=fg, anchor="w", tags=uid)
            back = self.__ui_polygon(
                ((x, starty-font_height/2), (x+maxwidth, starty+font_height/2)), fill=bg, outline=bg, width=self.TINUI_RADIUS_SMALL, tags=uid
            )
            self.tag_lower(back, icon)
            for item in (icon, text, back):
                self.tag_bind(item, "<Enter>", lambda _, index=cnt: mouse_in(index))
                self.tag_bind(item, "<Leave>", lambda _, index=cnt: mouse_out(index))
                self.tag_bind(item, "<Button-1>", lambda _, index=cnt: navigate(index))
            menus.append((icon, text, back))
            starty += font_height + self.scale_value(15)
            cnt += 1
        self.tag_raise(line)
        dx, dy = self.__auto_anchor(uid, pos, anchor)
        x += dx
        y = pos[1] + font_height + self.scale_value(15) + dy if widget else pos[1] + dy
        self.itemconfig(line, state='normal')
        self.moveto(line, 0, 0) # 测量线段描边造成的坐标偏移
        _line_off = self.coords(line)
        line_offx, line_offy = _line_off[0], _line_off[1]
        navigate(0)
        uid.layout = __layout
        funcs = FuncList(1)
        funcs.navigate = navigate
        return topicon, topback, line, menus, funcs, uid

    def add_labels(self, pos:tuple, fg='#000000', bg='#fdfdfd', activefg='#1b1b1b', activebg='#f9f9f9', outline='#eeeeee', font=None, widget=True, anchor='nw', command=None): # 绘制一个标签栏
        def mouse_in(_):
            self.itemconfig(plustext, fill=activefg)
            self.itemconfig(plusback, fill=activebg)
        def mouse_out(_):
            self.itemconfig(plustext, fill=fg)
            self.itemconfig(plusback, fill=bg)
        def mouse_click(_):
            if callable(command):
                label, oncancel = command()
                if label is not None:
                    add(label, oncancel)
        def __layout(x1, y1, x2, y2, expand=False):
            nonlocal endx, endy, startx
            if not expand:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2), anchor)
            else:
                dx, dy = self.__auto_layout(uid, (x1, y1, x2, y2))
            endx += dx
            startx += dx
            endy += dy
        def add(label:str, oncancel=None):
            nonlocal endx
            def on_enter(_):
                self.itemconfig(cancelt, fill=fg)
            def on_leave(_):
                self.itemconfig(cancelt, fill=bg)
            def on_click(_):
                nonlocal endx
                oncancel(label)
                self.delete(text, back, line, cancelt)
                index = labell[-1]
                for items in labels[index:]:
                    items[-1] -= 1
                    for item in items[:-1]:
                        self.move(item, -width, 0)
                if widget:
                    self.move(plusuid, -width, 0)
                endx -= width
                labels.pop(index)
            text = self.create_text(endx, endy, text=label, font=font, fill=fg, tags=uid)
            textuid = f'label-text-{text}'
            self.addtag_withtag(textuid, text)
            bbox = self.bbox(text)
            height = bbox[3]-bbox[1]
            if height%2 == 0:
                height += 1
            linew = height+self.scale_value(2)
            back = self.create_line(bbox[0]-self.scale_value(2), endy, bbox[2]+self.scale_value(2), endy, fill=bg, width=height, tags=(uid,textuid), capstyle='round')
            line = self.create_line(bbox[0]-self.scale_value(2), endy, bbox[2]+self.scale_value(2), endy, fill=outline, width=linew, tags=(uid,textuid), capstyle='round')
            self.tag_raise(back)
            self.tag_raise(text)
            labell = [text, back, line]
            if callable(oncancel):
                self.move(text, -self.scale_value(3), 0)
                cancelt = self.create_text(bbox[2]-self.scale_value(2), endy, anchor='w', text='\uE711', font=segoe_font, tags=(uid,textuid), fill=bg)
                self.tag_bind(cancelt, '<Enter>', on_enter)
                self.tag_bind(cancelt, '<Leave>', on_leave)
                self.tag_bind(cancelt, '<Button-1>', on_click)
                labell.append(cancelt)
            bbox = self.bbox(line)
            width = bbox[2]-bbox[0]
            self.__auto_anchor(textuid, (endx,endy), 'w')
            self.dtag(textuid)
            endx += width
            labell.append(labels.__len__())
            if widget:
                self.move(plusuid, width, 0)
            labels.append(labell)
        def get():
            return labels.copy()
        def clear():
            nonlocal endx
            for items in labels:
                self.delete(*items[:-1])
            labels.clear()
            if widget:
                dx = startx-endx
                self.move(plusuid, dx, 0)
            endx = startx
        font = font or self.__get_font(-2)
        font = tkfont.Font(font=font)
        font_size = font.cget("size")+1
        segoe_font = f'{{Segoe Fluent Icons}} {font_size}'
        endx, endy = pos
        startx = endx
        labels = [] # [[text, back, line, [cancelt], index], ...]
        plustext = self.create_text(endx, endy, text='\uF8AA', font=segoe_font, fill=fg)
        uid = TinUIString(f"labels-{plustext}")
        plusuid = uid+'plus'
        self.itemconfig(plustext, tags=(uid, plusuid))
        bbox = self.bbox(plustext)
        pluswidth = (bbox[2]-bbox[0])*2//3
        plusheight = bbox[3]-bbox[1]
        if plusheight%2 == 0:
            plusheight += 1
        pluslinew = plusheight+self.scale_value(2)
        plusback = self.create_line(endx-pluswidth, endy, endx+pluswidth, endy, width=plusheight, capstyle='round', tags=(uid, plusuid), fill=bg) # 背景
        self.create_line(endx-pluswidth, endy, endx+pluswidth, endy, width=pluslinew, capstyle='round', tags=(uid, plusuid), fill=outline) # 边框
        self.tag_raise(plusback)
        self.tag_raise(plustext)
        self.tag_bind(plusuid, '<Enter>', mouse_in)
        self.tag_bind(plusuid, '<Leave>', mouse_out)
        self.tag_bind(plusuid, '<Button-1>', mouse_click)
        _, dy = self.__auto_anchor(uid, pos)
        endy += dy
        if not widget:
            self.delete(plusuid)
            self.dtag(plusuid)
        funcs = FuncList(3)
        funcs.add = add
        funcs.get = get
        funcs.clear = clear
        uid.layout = __layout
        return funcs, uid

class TinUI(BasicTinUI):
    """对BasicTinUI的封装，添加了滚动条自动刷新"""

    def __init__(self, master, update: bool = True, update_time: int = 1000, **kw):
        self.frame = Frame(master)
        self.vbar = ttk.Scrollbar(self.frame)
        self.vbar.pack(side=RIGHT, fill=Y)
        ###
        kw.update({"yscrollcommand": self.vbar.set})
        BasicTinUI.__init__(self, self.frame, **kw)
        self.pack(fill=BOTH, expand=True)
        self.vbar["command"] = self.yview
        ###
        self.hbar = Scrollbar(self.frame, orient="horizontal", command=self.xview)
        self.hbar.pack(side=BOTTOM, fill=X)
        self.config(xscrollcommand=self.hbar.set)
        # Copy geometry methods
        canvas_meths = vars(Canvas).keys()
        methods = vars(Pack).keys() | vars(Grid).keys() | vars(Place).keys()
        methods = methods.difference(canvas_meths)
        for m in methods:
            if m[0] != "_" and m != "config" and m != "configure":
                setattr(self, m, getattr(self.frame, m))
        self._update_after_id = None
        self._mousewheel_bind = self.bind("<MouseWheel>", self.set_y_view, True)
        self._configure_bind = self.bind("<Configure>", lambda _: self.update__(), True)
        self.bind("<Destroy>", self.__on_destroy, True)
        self.update_time = update_time
        if update == False:
            self.unbind("<Configure>", self._configure_bind)

    def set_y_view(self, event):
        if event.state == 0:  # 纵向滚动
            self.yview_scroll(int(-1 * (event.delta / 120)), "units")
        elif event.state == 1:  # 横向滚动
            self.xview_scroll(int(-1 * (event.delta / 120)), "units")

    def update__(self):  # 更新宽高
        try:
            bbox = self.bbox("all")
            width, height = bbox[2:]
            if height <= self.winfo_height():
                self.vbar.pack_forget()
            else:
                self.vbar.pack(before=self, side=RIGHT, fill=Y)
            if width <= self.winfo_width():
                self.hbar.pack_forget()
            else:
                self.hbar.pack(side=BOTTOM, fill=X)
            self.config(scrollregion=bbox)
        except:
            pass
        else:
            self._update_after_id = self.after(self.update_time, self.update__)

    def __on_destroy(self, event):
        if event.widget is not self:
            return
        try:
            if self._update_after_id:
                self.after_cancel(self._update_after_id)
        except:
            pass
        try:
            if self._configure_bind:
                self.unbind("<Configure>", self._configure_bind)
        except:
            pass
        try:
            if self._mousewheel_bind:
                self.unbind("<MouseWheel>", self._mousewheel_bind)
        except:
            pass


# TinUIXml、TinUIXmlFunc、TinUIXmlFuncDict已拆分至TinUIXml.py，并在文件顶部导入


# tinui_dir=os.path.dirname(os.path.abspath(__file__))
# TinUIFont.init_font_manager()
# TinUIFont.load_font(tinui_dir+"\\Segoe Fluent Icons.ttf")


# 此行（不含）以下代码不受GPLv3、LGPLv3许可证的限制，可以自由使用、修改、分发等。
if __name__ == "__main__":

    def test(event):
        a.title("TinUI Test")
        b.add_paragraph(
            (50, 150),
            "这是TinUI按钮触达的事件函数回显，此外，窗口标题也被改变、首行标题缩进减小",
        )  # ,font='{A019-Sounso Quality} 12')
        b.coords(m, 100, 5)

    def __test4(prog):
        progressgoto(prog)

    def test4(event):
        for i in range(1, 101):
            a.after(i * 20, lambda i=i: __test4(i))

    def test5(result):
        b.itemconfig(scale_text, text="当前选值：" + str(result))

    def test6():
        for i in range(0, 5):
            num = i
            xml = f'''
    <tinui><line x='{num * 10 + 5}'><label text='这是第{num}个BasicTinUI组件'></label></line>
    <line><button text='功能按钮' command='lambda event:print("第{i}个功能按钮")'></button>
    <combobox width='80' text='可选测试' content='("{i}","其它")'></combobox></line></tinui>'''
            ppgl[i][2].loadxml(xml)

    def test7():
        ntvdict = ntb.getvdict()
        num = 1
        for i in ntvdict:
            uxml = ntvdict[i][1]  # tinuixml
            ui = uxml.ui
            ui.config(bg='#f3f3f3')
            xml = f"""
    <tinui><line><button text='这是第{num}个BasicTinUI组件' command='print'></button></line>
    <line><label text='TinUI的标签栏视图'></label><label text='每个都是单独页面'></label></line>
    </tinui>"""
            uxml.loadxml(xml)
            num += 1

    def test8(rbtext):
        print(f"单选组控件选值=>{rbtext}")

    def test9():
        def new_title(*e):
            ntb.newtitle(newnotepage, "一个崭新的标题")

        newnotepage = ntb.addpage("newpage")
        uxml = ntb.getvdict()[newnotepage][1]  # tinuixml
        uxml.funcs["newtitle"] = new_title
        uxml.loadxml("""<tinui><line><button text='这是一个新的标题栏窗口' command='self.funcs["newtitle"]'></button></line>
    <line><label text='TinUI的标签栏视图'></label><label text='每个都是单独页面'></label></line>
    </tinui>""")

    def test10(tag):
        b.itemconfig(pivott, text="pivot text: " + tag)

    def test11_1(e):
        wffunc.start()

    def test11_2(e):
        wffunc.end()

    def test12(cid):
        for i in cid:
            print(trvbox.itemcget(trvl[i][0], "text") + "/", end="")
        print("")

    def test13(state):
        if state:
            b.itemconfig(tgbutton, text="状态开关按钮：开启")
        else:
            b.itemconfig(tgbutton, text="状态开关按钮：关闭")

    def test14():
        return '标签', print

    a = Tk()
    a.geometry("700x700+5+5")
    a.iconbitmap("LOGO.ico")
    a.title("TinUI控件展示")

    b = TinUI(a, bg="white")
    # b.set_scale(scale_factor)
    b.pack(fill="both", expand=True)

    m = b.add_title(
        (600, 0),
        "TinUI is a modern way to show tkinter widget in your application, as they are drawn by tkinter canvas",
    )
    m1 = b.add_title((0, 680), "test TinUI scrolled", size=2, angle=24)
    b.add_paragraph((2000, 5), "location")
    b.add_paragraph(
        (20, 100), "下面的段落是测试画布的非平行字体显示效果，也是TinUI的简单介绍"
    )
    b.add_button(
        (250, 450),
        "测试按钮",
        activefg="white",
        activebg="red",
        command=test,
        anchor="center",
        maxwidth=100,
    )
    b.add_checkbutton((60, 430), "允许TinUI测试", command=print, anchor="w")
    b.add_label((10, 220), "这是由画布TinUI绘制的Label组件")
    uientry = b.add_entry((250, 330), 350, "", command=print, anchor="w")[0]
    uientry.insert(0, "请输入内容")
    b.add_button(
        (20, 170),
        "创建分割线",
        command=lambda event: b.add_separate((20, 200), 600),
        minwidth=200,
    )
    b.add_radiobutton(
        (50, 480),
        300,
        "sky is blue, water is blue, too. So, what is your heart",
        ("red", "blue", "black"),
        command=print,
    )
    b.add_link(
        (400, 500), "TinGroup知识库", "https://tinhome.bk-free02.com", anchor="nw"
    )
    b.add_link((400, 530), "执行print函数", print)
    b.add_link(
        (400, 560),
        "执行print目标函数",
        "https://smart-space.com.cn/",
        command=lambda url: print("open> " + url),
    )
    _,wait1,_=b.add_waitbar1((500,220))
    wait1.start()
    b.add_button((500,270),'停止等待动画',activefg='cyan',activebg='black',command=lambda _: wait1.stop())
    bu2 = b.add_button((700, 250), "nothing button 2")[1]
    bu3 = b.add_button((700, 300), "nothing button 3")[1]
    b.add_labelframe((bu2, bu3), "labelframe",bg='red')
    b.add_combobox(
        (600, 550),
        text="你有多大可能去珠穆朗玛峰",
        width=230,
        content=("20%", "40%", "60%", "80%", "100%", "1000%"),
    )
    b.add_button((600, 480), text="测试进度条（无事件版本）", command=test4)
    _, _, _, _, progressgoto, _, _ = b.add_progressbar((600, 510))
    b.add_table(
        (180, 630),
        data=(
            ("a", "space fans over the\nworld", "c"),
            ("you\ncan", "2", "3"),
            ("I", "II", "have a dream, then try your best to get it!"),
        ),
    )
    b.add_paragraph((300, 850), text="上面是一个表格")
    b.add_onoff((600, 100), anchor="se")
    b.add_spinbox(
        (680, 100), command=lambda string: print(f"{string.num}: {string}")
    )
    b.add_scalebar((680, 50), command=test5, direction="y")
    scale_text, _, _ = b.add_label((890, 50), text="当前选值：2")
    # b.add_info((710,140),info_text='this is info widget in TinUI, using TinUI\'s tooltip widget with its own style.',anchor='n')
    mtb = b.add_paragraph((0, 720), "测试菜单（右键单击）")
    b.add_menubar(
        mtb,
        font="微软雅黑 16",
        cont=(
            ("command", print, "\ue756"),
            ("menu", print, "\uede3"),
            "-",
            ("TinUI文本移动", test, "\ue7c2")
        ),
    )
    ttb = b.add_paragraph((10, 800), "TinUI能做些什么？")
    b.add_tooltip(ttb, "很多很多", delay=1)
    b.add_back(pos=(0, 0), uids=(ttb,), bg="cyan", fg="cyan")
    _, _, ok3, _ = b.add_waitbar3((600, 800), width=240)
    ok3.start()
    ok3.progress(45)
    b.add_button((600, 750), text="停止带状等待框", command=lambda _: ok3.stop())
    textbox = b.add_textbox(
        (890, 100),
        text="这是文本输入框，当然，无法在textbox的参数中绑定横向滚动"
        + "\n换行" * 30,
    )[0]
    textbox["wrap"] = "none"
    b.add_scrollbar((1095, 100), textbox)
    b.add_scrollbar((890, 305), textbox, direction="x")
    b.add_listbox(
        (890, 430),
        data=(
            "item1",
            "item2",
            "item3",
            "item4\n item4.1\n item4.2\n item4.3\n itme4.4\n item4.5",
            "item5 and item5.1 and item5.2 and item5.3",
        ),
        command=print,
    )
    uixml, add_ui_id = b.add_ui((150, 890), scrollbar=True, region="auto")[-2:]
    uixml.loadxml("""<tinui><line>
    <button text='button in child tinui'></button>
    <label text='you can use BasicTinUI in a father TinUI&#x000A;by using&#x000A;tinui.add_ui(...)'></label>
    </line><line>
    <label text='you can use&#x000A;manual function re-region&#x000A;also can use&#x000A;auto function&#x000A;just one&#x000A;like&#x000A;this'>
    </label>
    </line></tinui>""")
    ppgl = b.add_pipspager((400, 890), num=25)[0]
    test6()
    ntb = b.add_notebook((800, 900))[-2]
    for i in range(1, 11):
        if i == 5:  # 第五个不可删除:
            ntb.addpage("test" + str(i), "t" + str(i), cancancel=False)
        else:
            ntb.addpage("test" + str(i), "t" + str(i))
    ntb.showpage("t1")
    ntb.cannew(True, test9)
    test7()
    b.add_ratingbar((0, 1150), num=28, command=print)
    radiofuncs = b.add_radiobox(
        (320, 1150),
        content=("1", "2", "3", "", "新一行内容", "", "单选", "组", "控件"),
        command=test8,
    )[-2]
    radiofuncs.select(0)
    b.add_notecard((1200, 50))
    pivott = b.create_text(
        (1200, 400), text="pivot text", anchor="nw", font="微软雅黑 12"
    )
    b.add_pivot((1200, 300), command=test10)
    b.add_button2((1200, 180), text="圆角按钮", icon="\uf093", compound="top", minwidth=200)
    exux = b.add_expander((1200, 500))[2]
    exux.loadxml("""<tinui><line>
    <button2 text='拓展UI框架的按钮'></button2></line>
    <line>
    <paragraph text='拓展UI框架可以节省布局位置，能够使用TinUIXml为可拓展UI框架编写界面布局。' width='190'></paragraph>
    </line>
    <line><paragraph text='感觉如何？' width='190'></paragraph></line><line><ratingbar></ratingbar>
    </line></tinui>
    """)
    b.add_button((1220, 650), text="获取TinUI相关信息", command=test11_1)
    wf, _, _, wffunc, _ = b.add_waitframe((1220, 700), height=250)
    wf.add_paragraph((150, 100), text="Loading . . .", anchor="n")
    wf.add_button2((150, 150), text="取消等待❌", anchor="n", command=test11_2)
    lvitems = b.add_listview((1220, 980))[2]
    lvcontent = (
        ("BasicTinUI", "TinUI框架渲染核心", "https://tinui.smart-space.com.cn"),
        (
            "TinUI",
            "基于tkinter的现代元素控件框架",
            "https://smart-space.com.cn/project/TinUI/index.html",
        ),
        ("CSDN", "中文IT技术交流平台", "https://www.csdn.net/"),
        ("TinText", "新版TinML实现平台", "https://tintext.smart-space.com.cn/"),
        ("Smart-Space", "个人开发者名称", "https://smart-space.com.cn"),
    )
    for i in range(0, 5):
        lvitems[i][2].loadxml(f"""<tinui>
        <line>
        <line>
        <title text='{lvcontent[i][0]}'></title>
        <link text='相关链接' url='{lvcontent[i][2]}'></link>
        </line>
        <line>
        <label text='{lvcontent[i][1]}'></label>
        </line>
        </line>
        </tinui>""")
    trvl, _, trvbox, _, _ = b.add_treeview((1220, 1300), command=test12)
    try:
        b.add_image(
            (10, 1300), 200, 250, imgfile=__file__[:-8] + "image/LOGO.png"
        )  # 仅测试
    except Exception as err:
        print(err)
    tgbutton = b.add_togglebutton(
        (1200, 230), text="状态开关按钮：关闭", command=test13
    )[0]
    b.add_passwordbox((250, 1400), 350)
    b.add_picker((1400, 230), command=print)
    # b.add_menubutton((1500,50),'menubutton',widget=True,cont=(('command',print),('menu',(('cmd1',print),('cmd2',print))),'-',('TinUI文本移动',test)))
    b.add_menubutton(
        (1500, 50),
        "menubutton",
        icon="\ue700",
        cont=(("command", print), ("menu", print), "-", ("TinUI文本移动", test)),
    )
    b.add_barbutton((1500, 150))
    flylabel = b.add_label((1500, 500), text="点击展开浮出UI")[-1]
    _, flyxml, flyhide, _ = b.add_flyout(flylabel, offset=(-20, 0))
    flyxml.funcs["flyhide"] = flyhide
    flyxml.loadxml("""<tinui><line><paragraph text='浮出UI'></paragraph></line>
    <line><paragraph text='add_flyout(fid, anchor="...")'></paragraph></line>
    <line><paragraph text='使用hide关闭'></paragraph></line>
    <line><button2 text='关闭浮出UI控件' command="self.funcs['flyhide']"></button2>
    </line></tinui>""")
    bc = b.add_breadcrumb((1500, 350), anchor="n", command=print)[-2]
    for i in range(1, 4):
        bc.add(f"item{i}")
    b.add_segmentbutton(
        (1500, 450), content=("tkinter", "TinUI", "Other"), command=print
    )
    b.add_navigation((1500, 550))
    labels_funcs = b.add_labels((1500, 700), widget=True, command=test14)[-2]
    labels_funcs.add('label')
    labels_funcs.add('123')
    labels_funcs.add('标签')
    labels_funcs.clear()

    b.bind("<Destroy>", lambda e: b.clean_windows())

    a.mainloop()
