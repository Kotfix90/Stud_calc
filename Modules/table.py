from tksheet import Sheet
import pyperclip
import pandas as pd
import tkinter as tk
from tkinter import ttk

from backend import imgs, rtj_facings_data 
from root import root, icon

################################################################################ Ф-я для отображния df ################################################################################
def show_df_tree(rep_array, execution, flange_type, title="Данные о фланце"):
    
    # функция для копирования выделенных ячеек
    def copy_block(event=None):
        cells = sheet.get_selected_cells()
        if not cells:
            return
        rmin = min(r for r, _ in cells)
        rmax = max(r for r, _ in cells)
        cmin = min(c for _, c in cells)
        cmax = max(c for _, c in cells)

        queues = []
        for r in range(rmin, rmax + 1):
            row_vals = [str(sheet.get_cell_data(r, c)) for c in range(cmin, cmax + 1)]
            queues.append("\t".join(row_vals))
        pyperclip.copy("\n".join(queues))
    
    # Ф-я для настройки копирования
    def on_ctrl_key(event):
        is_c_keycode = event.keycode in {67}  # физическая клавиша "C"
        is_c_keysym  = event.keysym.lower() in {"c", "с"}  # лат./кирилл.
        if is_c_keycode or is_c_keysym:
            return copy_text(event)
    
    # Ф-я для настройки копирования выделенного текста
    def copy_text(event):
            try:
                # получаем выделенный текст
                selected = event.widget.get("sel.first", "sel.last")
                root.clipboard_clear()
                root.clipboard_append(selected)
            except tk.TclError:
                pass  # если ничего не выделено
            return "break"
    
    # Из массива достаем нужные df для формирования таблиц
    if len(rep_array) == 3: 
        surface_dimension = rep_array[0]
        df_flange = rep_array[1]
        report_text = rep_array[2]
        df = pd.concat([df_flange, surface_dimension], ignore_index=True)
    elif len(rep_array) == 2: 
        df_flange = rep_array[0]
        df = df_flange
        report_text = rep_array[1]
    else:print("Ошибка ф-ии:  \"show_df_tree\"")
    
    report_text = report_text.split("\n")
    
    table_win = tk.Toplevel(root)
    table_win.title(title)
    table_win.geometry("1800x800")
    table_win.iconphoto(False, icon)

    table_win.grid_columnconfigure(0, weight=5, uniform="cols")
    table_win.grid_columnconfigure(1, weight=1, uniform="cols")
    table_win.grid_rowconfigure(0, weight=1)

    # Размещение текста из отчета
    rep_text = tk.Text(table_win, state="normal")
    rep_text.grid(row=0, column=1, sticky="nsew")
    for _, row in enumerate(report_text, start=1):
        rep_text.insert("end", row + "\n")  
    rep_text.configure(state="disabled") 
    
    # Бинд Ctrl+c для копирования
    rep_text.bind("<Control-KeyPress>", on_ctrl_key)

    # Основной фрейм (всё кроме текста)
    main_frame = ttk.Frame(table_win,) 
    main_frame.grid_columnconfigure(0 ,weight=1, uniform="cols")
    main_frame.grid_columnconfigure(1 ,weight=1, uniform="cols")
    
    main_frame.grid_rowconfigure(0 ,weight=1, uniform="cols")
    main_frame.grid_rowconfigure(1 ,weight=3, uniform="cols") 
        
    main_frame.grid(row=0, column=0, sticky="nsew")
    
    # Таблица на подобии Excel
    sheet = Sheet(main_frame, data=df.values.tolist(), headers=list(df.columns))
    sheet.grid(row=0, column=0, columnspan=2, sticky="nsew")


    # Опредедение действий объекта Sheet
    sheet.enable_bindings((
        "single_select",            # выбор ячейки
        "row_select",               # выбор строки
        "column_select",            # выбор столбца
        "copy",                     # Ctrl+C
        "rc_select",                # выделение правой кнопкой
        "arrowkeys",                # перемещение стрелками
        "right_click_popup_menu",   # меню по ПКМ
        "drag_select",              # протягивание мышкой (поддерживает Shift-диапазоны)
    ))
    sheet.set_options(editable=False) 
    
    # Привязка функции на копирование 
    sheet.bind("<Control-c>", copy_block) 

    
    # Ф-я для вставки изображений в frame
    def set_images(df_flange, frame, execution, flange_type, rep_array):
        # Картинки с эксизами
        ex_img, fl_img = imgs(execution, flange_type)  
            
        
            # Canvas для типа фланца
        fl_canvas = tk.Canvas(frame, width=fl_img.width(), height=fl_img.height())
        fl_canvas.grid(row=1, column=0, sticky="nsew")
        # Вкладываем изображение в Canvas 
        fl_canvas.create_image(0, 0, anchor="nw", image=fl_img)
        # Удержание ссылки
        fl_canvas.image = fl_img
        
        # Размещение значений на изображении для типа фланца 01
        if flange_type == '1' and (execution != 'RF' and execution != 'RTJ'):
            fl_canvas.create_text(110, 230, text=df_flange.loc[0, 'D'], angle=90)
            fl_canvas.create_text(136, 222, text=df_flange.loc[0, 'D1'], angle=90)
            fl_canvas.create_text(420, 158, text=df_flange.loc[0, 'c1'], angle=90)
            fl_canvas.create_text(420, 222, text=df_flange.loc[0, 'Dв1'], angle=90)
            fl_canvas.create_text(336, 485, text=df_flange.loc[0, 'b'], )
            fl_canvas.create_text(435, 57, text=df_flange.loc[0, 'n'], angle=90)
            fl_canvas.create_text(435, 18, text=df_flange.loc[0, 'd'], angle=90)
        # Размещение значений на изображении для типа фланца 11  
        elif flange_type == '11':
            fl_canvas.create_text(510, 220, text=df_flange.loc[0, 'D'], angle=90)
            fl_canvas.create_text(472, 220, text=df_flange.loc[0, 'D1'], angle=90)
            fl_canvas.create_text(446, 220, text=df_flange.loc[0, 'd1'], angle=90)
            fl_canvas.create_text(388, 448, text=df_flange.loc[0, 'b'])
            fl_canvas.create_text(323, 480, text=df_flange.loc[0, 'H'])
            fl_canvas.create_text(258, 444, text=df_flange.loc[0, 'H1'])
            fl_canvas.create_text(61, 217, text=df_flange.loc[0, 'Dn'], angle=90)
            fl_canvas.create_text(28, 214, text=df_flange.loc[0, 'Dm'], angle=90)
            fl_canvas.create_text(255, 69, text=df_flange.loc[0, 'n'], angle=90)
            fl_canvas.create_text(255, 17, text=df_flange.loc[0, 'd'], angle=90)
        # Размещение значений на изображении для типа фланца slip-on    
        elif flange_type == '1' and (execution == 'RF' or execution == 'RTJ'): 
            fl_canvas.create_text(295, 178, text=df_flange.loc[0, 'X'])
            fl_canvas.create_text(293, 207, text=df_flange.loc[0, 'B_STD'])
            fl_canvas.create_text(17, 356, text=df_flange.loc[0, 'RF'])
            fl_canvas.create_text(293, 351, text=df_flange.loc[0, 'R'])
            fl_canvas.create_text(293, 374, text=df_flange.loc[0, 'K'])
            fl_canvas.create_text(293, 397, text=df_flange.loc[0, 'O'])
            fl_canvas.create_text(548, 294, text=df_flange.loc[0, 'C'])
            fl_canvas.create_text(580, 266, text=df_flange.loc[0, 'Y'])
        # Размещение значений на изображении для типа фланца Welding neck   
        elif flange_type == '2':
            fl_canvas.create_text(188, 186, text=df_flange.loc[0, 'A'])
            fl_canvas.create_text(188, 248, text=df_flange.loc[0, 'B_STD'])
            fl_canvas.create_text(188, 303, text=df_flange.loc[0, 'X'])
            fl_canvas.create_text(188, 344, text=df_flange.loc[0, 'R'])
            fl_canvas.create_text(188, 363, text=df_flange.loc[0, 'K'])
            fl_canvas.create_text(188, 381, text=df_flange.loc[0, 'O'])
            fl_canvas.create_text(17, 341, text=df_flange.loc[0, 'RF'])
            fl_canvas.create_text(373, 235, text=df_flange.loc[0, 'Y'])
            fl_canvas.create_text(358, 303, text=df_flange.loc[0, 'C'])    
        else: print("Ф-я \"set_images\" - ошибка: Размещение значений на изображении для типа фланца")
        
        #Canvas для типа исполнения
        ex_canvas = tk.Canvas(frame, width=ex_img.width(), height=ex_img.height())
        ex_canvas.grid(row=1, column=1, sticky="nsew")
        # Вкалдываем изображение в Canvas 
        ex_canvas.create_image(0, 0, anchor="nw", image=ex_img)
        ex_canvas.image = ex_img
        # Размещение значений на изображении для типа исполнения B
        if execution == 'B':
            ex_canvas.create_text(290, 27, text=surface_dimension.loc[0, 'h'])
            ex_canvas.create_text(502, 420, text=surface_dimension.loc[0, 'D2'], angle=90)
        # Размещение значений на изображении для типа исполнения EF
        elif execution == 'EF':
            ex_canvas.create_text(92, 132, text=surface_dimension.loc[0, 'h1'])
            ex_canvas.create_text(172, 329, text=surface_dimension.loc[0, 'D4'], angle=90)
            ex_canvas.create_text(482, 125, text=surface_dimension.loc[0, 'h'])
            ex_canvas.create_text(565, 407, text=surface_dimension.loc[0, 'h2']) 
            ex_canvas.create_text(330, 326, text=surface_dimension.loc[0, 'D6'], angle=90) 
            ex_canvas.create_text(290, 334, text=surface_dimension.loc[0, 'D2'], angle=90) 
        elif execution == 'J':
            ex_canvas.create_text(155, 113, text=surface_dimension.loc[0, 'h'])
            ex_canvas.create_text(18, 357, text=surface_dimension.loc[0, 'D9'], angle=90)
            ex_canvas.create_text(84, 357, text=surface_dimension.loc[0, 'D8'], angle=90)
            ex_canvas.create_text(330, 333, text=surface_dimension.loc[0, 'h3'], angle=90)
            ex_canvas.create_text(462, 210, text=surface_dimension.loc[0, 'b2'])
        elif execution == 'RF':
            ex_canvas.destroy()
            
        elif execution == 'RTJ':
            
            # Загрузка данных по RTJ-поверхности (ЛЮТЫЙ КОСТЫЛЬ)
            mask_pressure = rtj_facings_data['Pressure_class'] == (df.loc[0, 'Pressure_class'])
            if True in mask_pressure.values:
               print("Для давления есть совпадение")
            else:
               print("Для давления отсутсвуют совпадения")

            temp_str = str(df.loc[0, 'DN'])
            temp_str = temp_str.replace('"', "").replace('\\', '/')
            
            mask_dn = rtj_facings_data['DN'] == temp_str
            if True in mask_dn.values:
                print("Для DN есть совпадение")
            else:
               print("Для DN отсутсвуют совпадения")
            current_rtj_face = rtj_facings_data[(rtj_facings_data['DN'] == temp_str) 
                                                & (rtj_facings_data['Pressure_class'] == (df.loc[0, 'Pressure_class']))].reset_index(drop=True)
               
            ex_canvas.create_text(99, 237, text=current_rtj_face.loc[0, 'F'])
            ex_canvas.create_text(191, 298, text=current_rtj_face.loc[0, 'E'])
            ex_canvas.create_text(408, 208, text=current_rtj_face.loc[0, 'K'])
            ex_canvas.create_text(410, 225, text=current_rtj_face.loc[0, 'P'])
            
    set_images(df_flange, main_frame, execution.get(), flange_type.get(), rep_array)
 