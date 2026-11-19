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

class TinUILight(TinUITheme):
    '''
    这是TinUI明亮模式的托管类，不是继承类
    调用时这需要注意文本和数据，样式类参数无需理会
    '''

    def __init__(self,ui:Union[TinUI,BasicTinUI],accent='#0067C0'):
        super().__init__(ui,'tinui-light-theme')
        self.label='light'
        # ===== 配色计算模型令牌 =====
        self.solid_background_fill_color_base = '#f3f3f3'   # SolidBackgroundFillColorBase（不透明）
        self.layer_fill_color_default = '#ffffff'           # LayerFillColorDefault
        self.control_fill_color_default = '#ffffff'         # ControlFillColorDefault（按钮常态）
        self.control_fill_color_secondary = '#f9f9f9'       # ControlFillColorSecondary（按钮 Hover）
        self.control_fill_color_tertiary = '#f9f9f9'        # ControlFillColorTertiary（按钮 Press）
        # α 沿用基类 Light 主题拟合值：layer 0.5 / control 0.70 / secondary 0.50 / tertiary 0.33
        # ===== 共有颜色 =====
        self.color_base = self.solid_background_fill_color_base          # #f3f3f3，画布基底
        self.color_outer = self.adjust_color_lightness(self.color_base, -0.04)  # ≈ #e9e9e9，暗外框
        self.color_layer = self.layer_bg(1)                              # #f9f9f9，一层平面
        self.color_white = '#ffffff'
        self.panel_line = '#e5e5e5'      # 面板分割线
        self.control_line = '#cccccc'    # 按钮描边
        self.hover_bg = '#eaeaea'        # 按钮/选项响应色
        self.list_active = '#f0f0f0'     # 菜单/列表项响应色
        self.text_primary = '#1a1a1a'    # 主要文本
        self.text_strong = '#1b1b1b'     # 主要文本（按钮/输入系列）
        self.text_active = '#191919'     # 文本响应色
        self.text_gray = '#868686'       # 灰色文本/禁用前景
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

    def set_accent_color(self,accent):
        self.accent_color = accent
        self.accent_light = self.adjust_color_lightness(accent, 0.2)
        self.accent_lslight = self.adjust_color_lightness(accent, 0.4)
        self.accent_dark = self.adjust_color_lightness(accent, -0.2)
        self.accentb_ab = self.adjust_color_lightness(accent, 0.09)
        self.accentb_l = self.adjust_color_lightness(accent, 0.078)
        self.accentb_al = self.adjust_color_lightness(accent, 0.169)
        self.accentb_ol = self.adjust_color_lightness(accent, 0.192)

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
            **{'fg':'#000000'},**kw})

    def add_paragraph(self,pos,*arg,**kw):
        return self.ui.add_paragraph(pos,*arg,**{
            **{'fg':'#000000'},**kw})

    def add_button(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_button(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],
                'activefg':self.text_primary,'activebg':ctl[1],
                'line':self.control_line,'linew':1,'activeline':self.control_line,
                'onfg':'#5d5d5d','onbg':ctl[2],'online':self.panel_line,
            },**kw})

    def add_checkbutton(self,pos,*arg,**kw):
        return self.ui.add_checkbutton(pos,*arg,**{
            **{
                'fontfg':self.text_primary,'fg':self.text_gray,'bg':'#ededed',
                'activefg':self.text_gray,'activebg':self.panel_line,
                'onfg':'white','onbg':self.accent_color
            },**kw})

    def add_label(self,pos,*arg,**kw):
        return self.ui.add_label(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':self.color_base,
                'outline':self.color_base
            },**kw})

    def add_entry(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_entry(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],
                'activefg':self.text_primary,'activebg':ctl[1],
                'onfg':'#000000','onbg':self.color_white,
                'line':self.panel_line,'activeline':self.panel_line,
                'outline':self.text_gray,'onoutline':self.accent_color,'insert':'#000000'
            },**kw})

    def add_passwordbox(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_passwordbox(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],
                'activefg':self.text_primary,'activebg':ctl[1],
                'onfg':'#000000','onbg':self.color_white,
                'line':self.panel_line,'activeline':self.panel_line,
                'outline':self.text_gray,'onoutline':self.accent_color,'insert':'#000000'
            },**kw})

    def add_separate(self,pos,*arg,**kw):
        return self.ui.add_separate(pos,*arg,**{
            **{'fg':self.panel_line},**kw})


    def add_radiobutton(self,pos,*arg,**kw):
        return self.ui.add_radiobutton(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':'#f2f2f2',
                'activefg':self.text_active,'activebg':self.color_outer,
            },**kw})

    def add_link(self,pos,*arg,**kw):
        return self.ui.add_link(pos,*arg,**{
            **{
                'fg':self.accent_light,
                'activefg':self.accent_light,'activebg':self.hover_bg,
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
                'fg':self.text_primary,'bg':ctl[0],
                'outline':'#c8c8c8',
                'activefg':self.text_primary,'activebg':ctl[1],
                'activeline':self.control_line,
                'onfg':'#5d5d5d','onbg':ctl[2],'online':self.panel_line,
                'listfg':self.text_primary,'listactivefg':self.text_active,'listactivebg':self.list_active,
                'listonfg':'#5C5C5C','listonbg':self.color_base,'listsel':self.list_active,
                'scrollbg':self.color_layer,'scrollcolor':'#999999','scrollon':'#89898b',
            },**kw})

    def add_progressbar(self,pos,*arg,**kw):
        return self.ui.add_progressbar(pos,*arg,**{
            **{
                'fg':self.text_gray,'bg':self.accent_color,'back':self.color_base,
                'fontc':'#79b8f8',
            },**kw})

    def add_table(self,pos,*arg,**kw):
        return self.ui.add_table(pos,*arg,**{
            **{
                'outline':'#dadad8','fg':'black','bg':self.color_white,
                'headbg':'#f4f4f2',
            },**kw})

    def add_onoff(self,pos,*arg,**kw):
        return self.ui.add_onoff(pos,*arg,**{
            **{
                'fg':'#5a5a5a','bg':'#ededed',
                'activefg':'#575757','activebg':self.panel_line,
                'onactivefg':self.color_white,'onactivebg':self.accent_color,
                'onfg':self.color_white,'onbg':self.accent_light,
            },**kw})

    def add_spinbox(self,pos,*arg,**kw):
        return self.ui.add_spinbox(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':'#fefefe','line':self.panel_line,
                'activefg':self.text_primary,'activebg':'#fafafa',
                'onfg':self.text_gray,'onbg':self.color_base,
                'boxfg':'#5f5f5f','boxbg':self.color_layer,
                'boxactivefg':'#5b5b5b','boxactivebg':self.list_active,
            },**kw})

    def add_image(self,pos,*arg,**kw):
        return self.ui.add_image(pos,*arg,**kw)

    def add_scalebar(self,pos,*arg,**kw):
        return self.ui.add_scalebar(pos,*arg,**{
            **{
                'fg':self.accent_color,'bg':self.text_gray,'activefg':self.accent_dark,
                'buttonbg':self.color_white,'buttonoutline':self.control_line,
            },**kw})

    def add_info(self,pos,*arg,**kw):
        # return self.ui.add_info(pos,*arg,**{
        #     **{
        #         'fg':'#0078d4','bg':'#f9f9f9','info_fg':'#1a1a1a',
        #     },**kw})
        ...

    def add_menubar(self,uid,*arg,**kw):
        return self.ui.add_menubar(uid,*arg,**{
            **{
                'fg':self.text_primary,'bg':self.color_layer,'line':'#dfdfdf',
                'activefg':self.text_active,'activebg':self.list_active,'activeline':self.list_active,
                'onfg':self.text_active,'onbg':self.color_base,'online':self.color_base,
            },**kw})

    def add_tooltip(self,uid,*arg,**kw):
        return self.ui.add_tooltip(uid,*arg,**{
            **{
                'fg':self.text_primary,'bg':'#efefef',
            },**kw})

    def add_waitbar3(self,pos,*arg,**kw):
        return self.ui.add_waitbar3(pos,*arg,**{
            **{
                'fg':self.accent_color,'bg':self.color_base,'okcolor':self.accent_color,
            },**kw})

    def add_textbox(self,pos,*arg,**kw):
        return self.ui.add_textbox(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':'white',
                'outline':self.text_gray,'onoutline':self.accent_color,
                'scrollbg':self.color_layer,'scrollcolor':'#8d8d8d','scrollon':'#8a8a8a',
            },**kw})

    def add_scrollbar(self,pos,widget,*arg,**kw):
        return self.ui.add_scrollbar(pos,widget,*arg,**{
            **{
                'bg':self.color_layer,'color':'#8d8d8d',
                'oncolor':'#8a8a8a',
            },**kw})

    def add_listbox(self,pos,*arg,**kw):
        return self.ui.add_listbox(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':'#f2f2f2',
                'activefg':self.text_active,'activebg':self.color_outer,
                'onfg':self.text_active,'onbg':'#ececec','sel':self.accent_lslight,
                'scrollbg':self.color_layer,'scrollcolor':'#8d8d8d','scrollon':'#8a8a8a',
            },**kw})

    # def add_canvas(self,pos,*arg,**kw):
    #     return self.ui.add_canvas(pos,*arg,**{
    #         **{
    #             'outline':'#808080','linew':1,
    #             'scrollbg':'#f9f9f9','scrollcolor':'#8d8d8d','scrollon':'#8a8a8a',
    #         },**kw})

    def add_ui(self,pos,*arg,**kw):
        return self.ui.add_ui(pos,*arg,**{
            **{
                'bg':self.color_layer,
                'scrollbg':self.color_layer,'scrollcolor':'#8a8a8a','scrollon':'#8a8a8a',
            },**kw})

    def add_pipspager(self,pos,*arg,**kw):
        return self.ui.add_pipspager(pos,*arg,**{
            **{
                'bg':self.color_base,'fg':self.text_gray,
                'buttonfg':'#8a8a8a','buttonbg':self.color_layer,
                'activefg':'#5f5f5f','activebg':self.color_layer,
                'buttononfg':'#5f5f5f','buttononbg':self.color_layer,
            },**kw})

    def add_notebook(self,pos,*arg,**kw):
        return self.ui.add_notebook(pos,*arg,**{
            **{
                'color':self.color_base,'fg':'#5d5d5d','bg':self.color_base,
                'activefg':'#595959','activebg':self.hover_bg,
                'onfg':self.text_primary,'onbg':self.color_layer,
                'scrollbg':self.color_layer,'scrollcolor':'#8d8d8d','scrollon':'#8a8a8a',
                'buttonfg':'#5c5c5c','buttonbg':self.color_base,
                'buttonactivefg':'#595959','buttonactivebg':self.hover_bg,
                'buttononfg':'#595959','buttononbg':'#ededed',
            },**kw})

    def add_ratingbar(self,pos,*arg,**kw):
        return self.ui.add_ratingbar(pos,*arg,**{
            **{
                'fg':'#5d5d5d','bg':self.color_base,
                'onfg':self.accent_color,'onbg':self.accent_color,
            },**kw})

    def add_radiobox(self,pos,*arg,**kw):
        return self.ui.add_radiobox(pos,*arg,**{
            **{
                'fontfg':'black','fg':'#8b8b8b','bg':'#ededed',
                'activefg':'#898989','activebg':self.panel_line,
                'onfg':self.accent_color,'onbg':self.color_white,
            },**kw})

    def add_notecard(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_notecard(pos,*arg,**{
            **{
                'tfg':self.text_strong,'tbg':ctl[0],'fg':self.text_primary,
                'bg':'#f4f4f4','sep':self.panel_line,
            },**kw})

    def add_pivot(self,pos,*arg,**kw):
        return self.ui.add_pivot(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':'',
                'activefg':'#5c5c5c','activecolor':self.accent_color,
                'onfg':self.text_gray,'onbg':'',
            },**kw})

    def add_button2(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_button2(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],
                'activefg':self.text_primary,'activebg':ctl[1],
                'line':self.control_line,'linew':1,'activeline':self.control_line,
                'onfg':'#5d5d5d','onbg':ctl[2],'online':self.panel_line,
            },**kw})

    def add_accentbutton(self,pos,*arg,**kw):
        return self.ui.add_accentbutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':self.accent_color,
                'activefg':self.color_white,'activebg':self.accentb_ab,
                'line':self.accentb_l,'linew':1,'activeline':self.accentb_al,
                'onfg':'#C2DAEF','onbg':self.accentb_ol,'online':self.accentb_ol,
            },**kw})

    def add_toolbutton(self,pos,*arg,**kw):
        plane = self.layer_bg(self.current_layer() - 1) or self.color_base
        return self.ui.add_toolbutton(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':plane,
                'activefg':self.text_active,'activebg':self.hover_bg,
                'line':plane,'linew':1,'activeline':self.hover_bg,
                'onfg':'#5A5A5A','onbg':'#EDEDED','online':'#EDEDED',
            },**kw})

    def add_warningbutton(self,pos,*arg,**kw):
        return self.ui.add_warningbutton(pos,*arg,**{
            **{
                'fg':self.color_white,'bg':'#C42B1C',
                'activefg':self.color_white,'activebg':'#E04030',
                'line':"#CF2A1B",'linew':1,'activeline':"#CC4A3E",
                'onfg':"#EFC2C2",'onbg':"#CB3E49",'online':"#D52E3C",
            },**kw})

    def add_expander(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_expander(pos,*arg,**{
            **{
                'tfg':self.text_strong,'tbg':ctl[0],
                'bg':'#f4f4f4','sep':self.panel_line,
                'buttonfg':self.text_strong,'buttonbg':ctl[0],'buttonline':ctl[0],
                'activefg':self.text_primary,'activebg':'#f2f2f2','activeline':'#f2f2f2',
                'onfg':self.text_primary,'onbg':ctl[2],'online':ctl[2],
            },**kw})

    def add_waitframe(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_waitframe(pos,*arg,**{
            **{
                'fg':ctl[0],'bg':ctl[1],
            },**kw})

    def add_listview(self,pos,*arg,**kw):
        return self.ui.add_listview(pos,*arg,**{
            **{
                'bg':self.color_base,'activebg':self.hover_bg,'oncolor':self.accent_color,
                'scrobg':'#f8f8f8','scroc':self.text_gray,'scrooc':'#898989',
            },**kw})

    def add_treeview(self,pos,*arg,**kw):
        return self.ui.add_treeview(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':self.color_base,
                'activefg':self.text_active,'activebg':self.hover_bg,
                'onfg':'#5a5a5a','onbg':'#ededed',
                'selfg':self.text_primary,'selbg':self.hover_bg,
                'oncolor':self.accent_color,'signcolor':'#8a8a8a',
            },**kw})

    def add_togglebutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_togglebutton(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],'line':self.control_line,
                'activefg':self.text_primary,'activebg':ctl[1],'activeline':self.control_line,
                'onfg':self.color_white,'onbg':self.accent_color,'online':self.accent_dark,
                'onactivefg':self.color_white,'onactivebg':self.accentb_ab,'onactiveline':self.accentb_al,
            },**kw})

    def add_picker(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_picker(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],
                'outline':'#ececec','activefg':self.text_strong,
                'activebg':ctl[1],'onfg':'#eaecfb','onbg':self.accent_color,
                'buttonfg':self.text_primary,'buttonbg':ctl[0],
                'buttonactivefg':self.text_primary,'buttonactivebg':self.list_active,
                'buttononfg':self.text_primary,'buttononbg':self.color_base,
            },**kw})

    def add_menubutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_menubutton(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':ctl[0],'line':self.control_line,
                'activefg':self.text_primary,'activebg':ctl[1],'activeline':self.control_line,
                'onfg':'#5d5d5d','onbg':ctl[2],'online':self.panel_line,
                'menuonfg':self.text_active,'menuonbg':self.list_active,'menuonline':self.list_active,
            },**kw})

    def add_barbutton(self,pos,*arg,**kw):
        return self.ui.add_barbutton(pos,*arg,**{
            **{
                'fg':'#636363','bg':self.color_base,'line':self.color_base,
                'activefg':self.text_active,'activebg':self.hover_bg,'activeline':self.hover_bg,
                'onfg':'#5a5a5a','onbg':'#ededed','online':'#ededed','sepcolor':self.panel_line,
            },**kw})

    def add_flyout(self,fid,*arg,**kw):
        return self.ui.add_flyout(fid,*arg,**{
            **{
                'line':'#dcdcdc','bg':self.color_layer,
            },**kw})

    def add_back(self,pos,*arg,**kw):
        return self.ui.add_back(pos,*arg,**{
            **{
                'fg':self.color_base,'bg':self.color_base,
            },**kw})

    def add_breadcrumb(self,pos,*arg,**kw):
        return self.ui.add_breadcrumb(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':self.color_base,'activefg':'#5c5c5c'
            },**kw})

    def add_segmentbutton(self,pos,*arg,**kw):
        ctl = self._ctl()
        return self.ui.add_segmentbutton(pos,*arg,**{
            **{
                'fg':self.text_active,'bg':self.color_base,
                'activefg':self.text_active,'activebg':self.hover_bg,
                'onbg':ctl[0],
                'line':self.hover_bg,'sign':self.accent_color
        },**kw})

    def add_navigation(self,pos,*arg,**kw):
        return self.ui.add_navigation(pos,*arg,**{
            **{
                'fg':self.text_primary,'bg':self.color_base,
                'activefg':self.text_active,'activebg':self.hover_bg,
                'onfg':self.text_active,'onbg':self.hover_bg,'oncolor':self.accent_color
            },**kw})

    def add_labels(self,pos,*arg,**kw):
        return self.ui.add_labels(pos,*arg,**{
            **{
                'fg':self.text_strong,'bg':'#fdfdfd',
                'activefg':self.text_strong,'activebg':self.color_layer,
                'outline':'#eeeeee'
            },
            **kw
        })
