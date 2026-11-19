"""
配色计算模型效果预览
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tkinter import Tk

from TinUI import BasicTinUI, TinUIXml
from theme.tinuilight import TinUILight
from theme.tinuidark import TinUIDark

LOGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'LOGO.ico')
LEVELS = 5

THEMES = (TinUILight, TinUIDark)

if sys.platform == 'win32':
    from ctypes import windll

    shcore = windll.shcore
    shcore.SetProcessDpiAwareness(2)
    scale_factor = shcore.GetScaleFactorForDevice(0) / 100
else:
    scale_factor = 1.0


def layer_panel(u, level: int) -> str:
    tag = f'L{level - 1}'
    inner = ''
    if level < LEVELS:
        inner = f"\n        <child weight='1'>{layer_panel(u, level + 1)}</child>"
    return f"""<verticalpanel level='{level}' padding='12,12,12,12' bd='17' spacing='8' line='{u.panel_line}' linew='1'>
          <child><paragraph text='{tag}' width='480'/></child>
          <child size='60'>
            <horizonpanel level='{level}' spacing='8'>
              <child><button2 text='按钮' minwidth='100' anchor='w'/></child>
              <child><togglebutton text='开关' anchor='w'/></child>
              <child><entry width='120' anchor='w'/></child>
            </horizonpanel>
          </child>
          {inner}
        </verticalpanel>"""


def build(root, column, theme_cls):
    b = BasicTinUI(root)
    b.grid(row=0, column=column, sticky='nsew')
    b.set_scale(scale_factor)

    u = theme_cls(b)
    xml = TinUIXml(u)
    xml.environment(globals())

    xml_src = f"""<tinui layout='panel' root='vertical' level='1' margin='10' spacing='8'>
  <child weight='1'>
    {layer_panel(u, 1)}
  </child>
</tinui>"""
    xml.loadxml(xml_src)


window = Tk()
window.title('TinUI 配色计算模型 · Light / Dark')
window.geometry(f'{int(1240 * scale_factor)}x{int(780 * scale_factor)}+5+5')
window.minsize(int(1000 * scale_factor), int(600 * scale_factor))
if os.path.isfile(LOGO):
    window.iconbitmap(LOGO)

window.grid_rowconfigure(0, weight=1)
window.grid_columnconfigure(0, weight=1)
window.grid_columnconfigure(1, weight=1)

for column, theme_cls in enumerate(THEMES):
    build(window, column, theme_cls)

window.mainloop()
