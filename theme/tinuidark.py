from typing import Union
import os
import sys

try:  #作为tinui包的子模块被导入（pip安装）
    from .. import TinUI, BasicTinUI, TinUITheme
    from ..TinUIPanel import ExpandPanel, VerticalPanel, HorizonPanel, CardPanel, PanelSash
except ImportError:  #源码目录
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from TinUI import TinUI, BasicTinUI, TinUITheme
    from TinUIPanel import ExpandPanel, VerticalPanel, HorizonPanel, CardPanel, PanelSash

class TinUIDark(TinUITheme):
    '''
    这是TinUI黑暗模式的托管类，不是继承类
    调用时这需要注意文本和数据，样式类参数无需理会
    '''

    def __init__(self,ui:Union[TinUI,BasicTinUI],accent='#4CC2FF'):
        super().__init__(ui,'tinui-dark-theme')
        self.label='dark'
        # ===== 配色计算模型令牌 =====
        self.solid_background_fill_color_base = '#202020'   # SolidBackgroundFillColorBase（不透明）
        self.layer_fill_color_default = '#3c3c3c'           # LayerFillColorDefault
        self.control_fill_color_default = '#ffffff'         # ControlFillColorDefault（按钮常态，0x0F）
        self.control_fill_color_secondary = '#ffffff'       # ControlFillColorSecondary（按钮 Hover，0x15）
        self.control_fill_color_tertiary = '#ffffff'        # ControlFillColorTertiary（按钮 Press，0x08）
        self.layer_fill_color_alpha = 0.25                  # α=0.25
        self.control_fill_color_default_alpha = 0x0F / 255  # ≈5.88%
        self.control_fill_color_secondary_alpha = 0x15 / 255  # ≈8.24%
        self.control_fill_color_tertiary_alpha = 0x08 / 255   # ≈3.14%
        # ===== 共有颜色 =====
        self.color_base = self.solid_background_fill_color_base          # #202020，画布基底
        self.color_outer = self.adjust_color_lightness(self.color_base, -0.04)  # ≈ #1e1e1e，暗外框
        self.color_layer = self.layer_bg(1)                              # #272727，一层
        self.color_layer2 = self.layer_bg(2)                             # #2c2c2c，二层
        self.color_white = '#ffffff'
        self.color_black = '#000000'
        self.panel_line = '#1d1d1d'      # 面板分割线
        self.control_line = '#303030'    # 控件描边
        self.text_dim = '#cfcfcf'        # 弱文本
        self.text_gray = '#9a9a9a'       # 灰色文本/禁用前景
        self.text_press = '#cecece'      # 按下文本
        self.scroll_gray = '#9f9f9f'     # 滚动条滑块
        self.scroll_on = '#a0a0a0'       # 滚动条滑块响应色
        self.scroll_bg = '#2e2e2e'       # 滚动条轨道
        self.list_active = '#383838'     # 菜单/列表项响应色
        self.surface = '#2b2b2b'         # 表面（列表/标题）
        self.hover_gray = '#2a2a2a'      # 响应色
        self.hover_strong = '#373737'    # 强响应色
        self.press_gray = '#343434'      # 按下色（菜单/选项）
        self.press_soft = '#292929'      # 按下色（树/工具栏）
        self.background_colors = [         # 面板层级：暗外框 + L0~L4
            self.color_outer,
            *(self.layer_bg(i) for i in range(5)),
        ]
        self._ctl_rest, self._ctl_hover, self._ctl_press = self.control_colors(1)
        self.ui['background'] = self.color_base
        self.set_accent_color(accent)

    def _ctl(self):
        level = self.current_layer()
        normal, hover, pressed = self.control_colors(level)
        if not (normal and hover and pressed):
            return self._ctl_rest, self._ctl_hover, self._ctl_press
        return normal, hover, pressed

    def _panel_bg(self, level):
        level = max(0, min(int(level), len(self.background_colors) - 1))
        return self.background_colors[level]

    def set_accent_color(self, accent):
        self.accent_color = accent
        self.accent_light = self.adjust_color_lightness(accent, 0.2)
        self.accent_dark = self.adjust_color_lightness(accent, -0.2)
        self.accentb_ab = self.adjust_color_lightness(accent, -0.082)
        self.accentb_l = self.adjust_color_lightness(accent, 0.08)
        self.accentb_al = self.adjust_color_lightness(accent, -0.3)
        self.accentb_ol = self.adjust_color_lightness(accent, -0.15)

    def add_expandpanel(self,level=1,*arg,**kw):
        return ExpandPanel(self.ui,*arg,**{
            **{
                'bg':self._panel_bg(level),
                'line':self.panel_line
            },**kw})

    def add_verticalpanel(self,level=1,*arg,**kw):
        return VerticalPanel(self.ui,*arg,**{
            **{
                'bg':self._panel_bg(level),
                'line':self.panel_line
            },**kw})

    def add_horizonpanel(self,level=1,*arg,**kw):
        return HorizonPanel(self.ui,*arg,**{
            **{
                'bg':self._panel_bg(level),
                'line':self.panel_line
            },**kw})

    def add_cardpanel(self,level=1,*arg,**kw):
        return CardPanel(self.ui,*arg,**{
            **{
                'bg':self._panel_bg(level),
                'line':self.panel_line
            },**kw})

    def add_panelsash(self,parent_panel,level=1,*arg,**kw):
        return PanelSash(parent_panel,*arg,**{
            **{
                'bg':self._panel_bg(level),
                'line':self.panel_line
            },**kw})

    def add_title(self,pos,*arg,**kw):
        return self.ui.add_title(pos,*arg,**{
            **{'fg':self.color_white},
            **kw})

    def add_paragraph(self,pos,*arg,**kw):
        return self.ui.add_paragraph(pos,*arg,**{
            **{'fg':self.color_white},
            **kw})

    def add_button(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_button(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],
                'activefg':'#e8e8e8','activebg':ctl[1],
                'line':self.control_line,'linew':1,'activeline':self.control_line,
                'onfg':self.text_press,'onbg':ctl[2],'online':self.control_line,
            },**kw})

    def add_checkbutton(self,pos,*arg,**kw):
        return self.ui.add_checkbutton(pos,*arg,**{
            **{
                'fontfg':self.color_white,'fg':'#989898','bg':self.panel_line,
                'activefg':'#9E9E9E','activebg':self.hover_gray,
                'onfg':'black','onbg':self.accent_color,
            },**kw})

    def add_label(self,pos,*arg,**kw):
        return self.ui.add_label(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_base,
                'outline':self.color_base,
            },**kw})

    def add_entry(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_entry(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],
                'activefg':self.color_white,'activebg':ctl[1],
                'onfg':self.color_white,'onbg':'#1f1f1f',
                'line':self.control_line,'activeline':self.control_line,
                'outline':self.text_gray,'onoutline':self.accent_color,'insert':'#e0e0e0',
            },**kw})

    def add_passwordbox(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_passwordbox(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],
                'activefg':self.color_white,'activebg':ctl[1],
                'onfg':self.color_white,'onbg':'#1f1f1f',
                'line':self.control_line,'activeline':self.control_line,
                'outline':self.text_gray,'onoutline':self.accent_color,'insert':'#e0e0e0',
            },**kw})

    def add_separate(self,pos,*arg,**kw):
        return self.ui.add_separate(pos,*arg,**{
            **{
                'fg':'#323232',
            },**kw})

    def add_radiobutton(self,pos,*arg,**kw):
        return self.ui.add_radiobutton(pos,*arg,**{
            **{
                'fg':'#f2f2f2','bg':self.surface,
                'activefg':self.color_white,'activebg':self.hover_strong,
            },**kw})

    def add_link(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_link(pos,*arg,**{
            **{
                'fg':self.accent_light,
                'activefg':self.accent_light,'activebg':ctl[0],
            },**kw})

    def add_waitbar1(self,pos,*arg,**kw):
        return self.ui.add_waitbar1(pos,*arg,**{
            **{
                'fg':self.accent_color,'okcolor':self.accent_color,
            },**kw})

    def add_labelframe(self,uids:tuple,*arg,**kw):
        return self.ui.add_labelframe(uids,*arg,**{
            **{
                'fg':self.panel_line,'bg':self.color_base,
            },**kw})

    def add_combobox(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_combobox(pos,*arg,**{
            **{
                'fg':self.text_dim,'bg':ctl[0],'outline':self.control_line,
                'activefg':self.color_white,'activebg':ctl[1],'activeline':self.control_line,
                'onfg':self.text_press,'onbg':ctl[2],'online':self.control_line,
                'listfg':self.color_white,'listactivefg':self.color_white,'listactivebg':self.list_active,
                'listonfg':'#D1D1D1','listonbg':self.press_gray,'listsel':self.list_active,
                'scrollbg':self.color_layer2,'scrollcolor':self.scroll_gray,'scrollon':self.scroll_on,
            },**kw})

    def add_progressbar(self,pos,*arg,**kw):
        return self.ui.add_progressbar(pos,*arg,**{
            **{
                'fg':self.text_gray,'bg':self.accent_color,'back':self.color_base,
                'fontc':'#0000ff',
            },**kw})

    def add_table(self,pos,*arg,**kw):
        return self.ui.add_table(pos,*arg,**{
            **{
                'outline':self.text_gray,'fg':self.color_white,'bg':'#2d2d2d',
                'headbg':self.color_base,
            },**kw})

    def add_onoff(self,pos,*arg,**kw):
        return self.ui.add_onoff(pos,*arg,**{
            **{
                'fg':'#cccccc','bg':self.panel_line,
                'activefg':self.text_dim,'activebg':self.hover_gray,
                'onactivefg':self.color_black,'onactivebg':self.accent_dark,
                'onfg':self.color_black,'onbg':self.accent_color,
            },**kw})

    def add_spinbox(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_spinbox(pos,*arg,**{
            **{
              'fg':self.color_white,'bg':ctl[0],'line':self.control_line,
              'activefg':'#c0c0c0','activebg':ctl[1],
              'boxfg':self.text_dim,'boxbg':self.color_layer2,
              'boxactivefg':'#d2d2d2','boxactivebg':self.list_active,
              'onfg':self.scroll_gray,'onbg':self.press_gray,
            },**kw})

    def add_image(self,pos,*arg,**kw):
        return self.ui.add_image(pos,*arg,**kw)

    def add_scalebar(self,pos,*arg,**kw):
        return self.ui.add_scalebar(pos,*arg,**{
            **{
                'fg':self.accent_color,'bg':self.text_gray,'activefg':self.accent_dark,
                'buttonbg':'#454545','buttonoutline':'#353535',
            },**kw})

    def add_info(self,pos,*arg,**kw):
        # return self.ui.add_info(pos,*arg,**{
        #     **{
        #         'fg':'#b2b8f2','bg':'#2d2d2d','info_fg':'#ffffff',
        #     },**kw})
        ...

    def add_menubar(self,uid,*arg,**kw):
        return self.ui.add_menubar(uid,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_layer2,'line':'#3d3d3d',
                'activefg':self.color_white,'activebg':self.list_active,'activeline':self.list_active,
                'onfg':self.color_white,'onbg':self.press_gray,'online':self.press_gray,
            },**kw})

    def add_tooltip(self,uid,*arg,**kw):
        return self.ui.add_tooltip(uid,*arg,**{
            **{
                'fg':'#e8e8e8','bg':'#353535',
            },**kw})

    def add_waitbar3(self,pos,*arg,**kw):
        return self.ui.add_waitbar3(pos,*arg,**{
            **{
                'fg':self.accent_color,'bg':self.color_base,'okcolor':self.accent_color,
            },**kw})

    def add_textbox(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_textbox(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],
                'outline':self.text_gray,'onoutline':self.accent_color,
                'scrollbg':self.scroll_bg,'scrollcolor':self.scroll_gray,'scrollon':self.scroll_on,
            },**kw})

    def add_scrollbar(self,pos,widget,*arg,**kw):
        return self.ui.add_scrollbar(pos,widget,*arg,**{
            **{
                'bg':self.scroll_bg,'color':self.scroll_gray,'oncolor':self.scroll_on,
            },**kw})

    def add_listbox(self,pos,*arg,**kw):
        return self.ui.add_listbox(pos,*arg,**{
            **{
                'bg':self.surface,'fg':'white',
                'activefg':self.color_white,'activebg':self.hover_strong,
                'onfg':self.color_white,'onbg':'#333333','sel':self.accent_dark,
                'scrollbg':self.scroll_bg,'scrollcolor':self.scroll_gray,'scrollon':self.scroll_on,
            },**kw})

    # def add_canvas(self,pos,*arg,**kw):
    #     return self.ui.add_canvas(pos,*arg,**{
    #         **{
    #             'outline':'#808080','linew':1,
    #             'scrollbg':'#2e2e2e','scrollcolor':'#9f9f9f','scrollon':'#a0a0a0',
    #         },**kw})

    def add_ui(self,pos,*arg,**kw):
        return self.ui.add_ui(pos,*arg,**{
            **{
                'bg':self.color_layer,
                'scrollbg':self.color_layer,'scrollcolor':'#9d9d9d','scrollon':self.scroll_gray,
            },**kw})

    def add_pipspager(self,pos,*arg,**kw):
        return self.ui.add_pipspager(pos,*arg,**{
            **{
                'bg':self.color_base,'fg':self.text_gray,
                'buttonfg':self.scroll_gray,'buttonbg':self.color_layer2,
                'activefg':self.text_dim,'activebg':self.color_layer2,
                'buttononfg':self.text_dim,'buttononbg':self.color_layer2,
            },**kw})

    def add_notebook(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_notebook(pos,*arg,**{
            **{
                'color':self.color_base,'fg':'#cccccc','bg':self.color_base,
                'activefg':self.text_dim,'activebg':ctl[0],
                'onfg':self.color_white,'onbg':'#282828',
                'scrollbg':self.scroll_bg,'scrollcolor':self.scroll_gray,'scrollon':self.scroll_on,
                'buttonfg':'#cccccc','buttonbg':self.color_base,
                'buttonactivefg':self.text_dim,'buttonactivebg':ctl[0],
                'buttononfg':self.text_dim,'buttononbg':self.press_soft,
            },**kw})

    def add_ratingbar(self,pos,*arg,**kw):
        return self.ui.add_ratingbar(pos,*arg,**{
            **{
                'fg':'#cccccc','bg':self.color_base,
                'onfg':self.accent_color,'onbg':self.accent_color,
            },**kw})

    def add_radiobox(self,pos,*arg,**kw):
        return self.ui.add_radiobox(pos,*arg,**{
            **{
                'fontfg':self.color_white,'fg':'#939393','bg':self.hover_gray,
                'activefg':'#959595','activebg':self.hover_gray,
                'onfg':self.accent_color,'onbg':self.color_black,
            },**kw})

    def add_notecard(self,pos,*arg,**kw):
        return self.ui.add_notecard(pos,*arg,**{
            **{
                'tfg':self.color_white,'tbg':self.surface,'fg':self.color_white,
                'bg':self.color_layer,'sep':self.panel_line,
            },**kw})

    def add_pivot(self,pos,*arg,**kw):
        return self.ui.add_pivot(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':'',
                'activefg':'#cccccc','activecolor':self.accent_color,
                'onfg':'#969696','onbg':'',
            },**kw})

    def add_button2(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_button2(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],
                'activefg':self.color_white,'activebg':ctl[1],
                'line':self.control_line,'linew':1,'activeline':self.color_base,
                'onfg':self.text_press,'onbg':ctl[2],'online':self.control_line,
            },**kw})

    def add_accentbutton(self,pos,*arg,**kw):
        return self.ui.add_accentbutton(pos,*arg,**{
            **{
                'fg':self.color_black,'bg':self.accent_color,
                'activefg':self.color_black,'activebg':self.accentb_ab,
                'line':self.accentb_l,'linew':1,'activeline':self.accentb_al,
                'onfg':'#215069','onbg':self.accentb_ol,'online':self.accentb_ol,
            },**kw})

    def add_warningbutton(self,pos,*arg,**kw):
        return self.ui.add_warningbutton(pos,*arg,**{
            **{
                'fg':self.color_black,'bg':'#FF99A4',
                'activefg':self.color_black,'activebg':"#F57F90",
                'line':"#FC8290",'linew':1,'activeline':"#BD233A",
                'onfg':"#751F2C",'onbg':"#E96F81",'online':"#D83C5E",
            },**kw})

    def add_toolbutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        plane = self.layer_bg(self.current_layer() - 1) or self.color_base
        return self.ui.add_toolbutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':plane,
                'activefg':self.color_white,'activebg':ctl[0],
                'line':plane,'linew':1,'activeline':ctl[0],
                'onfg':self.text_press,'onbg':self.press_soft,'online':self.press_soft,
            },**kw})

    def add_expander(self,pos,*arg,**kw):
        return self.ui.add_expander(pos,*arg,**{
            **{
                'tfg':self.color_white,'tbg':self.surface,
                'bg':self.color_layer,'sep':self.panel_line,
                'buttonfg':self.color_white,'buttonbg':self.surface,'buttonline':self.surface,
                'activefg':self.color_white,'activebg':self.hover_strong,'activeline':self.hover_strong,
                'onfg':self.color_white,'onbg':'#333333','online':'#333333',
            },**kw})

    def add_waitframe(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_waitframe(pos,*arg,**{
            **{
                'fg':ctl[0],'bg':ctl[1],
            },**kw})

    def add_listview(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_listview(pos,*arg,**{
            **{
                'bg':self.color_base,'activebg':ctl[0],'oncolor':self.accent_color,
                'scrobg':self.scroll_bg,'scroc':self.text_gray,'scrooc':self.scroll_gray,
            },**kw})

    def add_treeview(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_treeview(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_base,
                'activefg':self.color_white,'activebg':ctl[0],
                'onfg':self.text_press,'onbg':self.press_soft,
                'selfg':self.color_white,'selbg':ctl[0],
                'oncolor':self.accent_color,'signcolor':'#9f9f9f',
            },**kw})

    def add_togglebutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_togglebutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],'line':self.control_line,
                'activefg':self.color_white,'activebg':ctl[1],'activeline':self.control_line,
                'onfg':self.color_black,'onbg':self.accent_color,'online':self.accent_dark,
                'onactivefg':self.color_black,'onactivebg':self.accentb_ab,'onactiveline':self.accentb_al,
            },**kw})

    def add_picker(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_picker(pos,*arg,**{
            **{
                'fg':self.text_dim,'bg':ctl[0],'outline':'#3c3c3c',
                'activefg':self.color_white,'activebg':ctl[1],
                'onfg':self.color_black,'onbg':self.accent_color,
                'buttonfg':self.color_white,'buttonbg':ctl[0],
                'buttonactivefg':self.color_white,'buttonactivebg':self.list_active,
                'buttononfg':self.color_white,'buttononbg':self.press_gray,
            },**kw})

    def add_menubutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_menubutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':ctl[0],'line':'#3d3d3d',
                'activefg':self.color_white,'activebg':ctl[1],'activeline':self.color_base,
                'onfg':self.text_press,'onbg':ctl[2],'online':self.control_line,
                'menuonfg':self.color_white,'menuonbg':self.list_active,'menuonline':self.list_active,
            },**kw})

    def add_barbutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_barbutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_base,
                'line':self.color_base,
                'activefg':self.text_press,'activebg':ctl[0],
                'onfg':self.text_press,'onbg':self.press_soft,
                'online':self.press_soft,'sepcolor':'#e5e5e5',
            },**kw})

    def add_flyout(self,fid,*arg,**kw):
        return self.ui.add_flyout(fid,*arg,**{
            **{
                'line':'#b0b0b0','bg':self.color_layer2,
            },**kw})

    def add_back(self,pos,*arg,**kw):
        return self.ui.add_back(pos,*arg,**{
            **{
                'fg':self.color_base,'bg':self.color_base,
            },**kw})

    def add_breadcrumb(self,pos,*arg,**kw):
        return self.ui.add_breadcrumb(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_base,'activefg':'#cccccc'
            },**kw})

    def add_segmentbutton(self,pos,*arg,**kw):
        return self.ui.add_segmentbutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.panel_line,
                'activefg':self.color_white,'activebg':self.hover_gray,
                'onbg':self.hover_gray,
                'line':self.control_line,'sign':self.accent_color
        },**kw})

    def add_navigation(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_navigation(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.color_base,
                'activefg':self.color_white,'activebg':ctl[0],
                'onfg':self.color_white,'onbg':ctl[0],'oncolor':self.accent_color
            },**kw})

    def add_labels(self,pos,*arg,**kw):
        return self.ui.add_labels(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.press_gray,
                'activefg':self.color_white,'activebg':'#3a3a3a',
                'outline':'#434343'
            },
            **kw
        })
