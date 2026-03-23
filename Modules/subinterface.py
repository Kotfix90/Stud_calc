import tkinter as tk
from tkinter import ttk
import numpy as np
import pandas as pd
from tkinter import messagebox
import tkinter.font as tkfont
from PIL import Image, ImageTk
import pyperclip
from openpyxl import Workbook
import tempfile, os, platform, subprocess
import win32com.client
import pythoncom
import os, tempfile, logging
import win32gui
import win32con
from collections import Counter

# логгер
logger = logging.getLogger("logger")

# Импорты из модулей
from root import root, main_bg, icon, style
from root import unique_entry_style, unique_combobox_style, unique_label_style, unique_radiobutton_style, unique_button_style

from backend import build_lengths_data, obtur_data, surface_flange_data, b1_data 
from backend import get_merged_table, stud_length, load_string_data, load_flange_data, step_and_thread, get_gasket_thikness, stud_round, ASME_get_flange_dimensions, asme_stud_length_counting, imgs

# Ф-я для проверки значнеия в поле
def check_value(tk_value, style_name, conf_butt):
    if not conf_butt.winfo_exists():
        return
        
    value = tk_value.get()
    if value.isdigit() and value != "" and value[0] != '0':
        style.configure(style_name, fieldbackground="Black") 
        conf_butt.configure(state="normal")
    else:
        style.configure(style_name, fieldbackground="Red") 
        conf_butt.configure(state="disabled")


# Ф-я расчёта (выбор стандарта)
def counting(StringVar_dict):
    new_dic = {key: val.get() for key, val in StringVar_dict.items()}
    # Вывод словаря в консоль для отладки
    print(new_dic)
    
    if new_dic["standart"] == '1':
        #print("расчёт по госту")
        surface_dim, dimensions, text = gost_counting(new_dic)
        return [surface_dim, dimensions, text]
    elif new_dic["standart"] == '2':
        #print("расчёт по asme")
        dimensions, text = asme_counting(new_dic)    
        return [dimensions, text]

# Ф-я для задания значения толщины фланца, если он не нормируется 
def  inp_flange_thickness(type_flange):
    # Переменная для вводимой толщины
    inputed_thickness = tk.StringVar(value="")
    
    new_wind = tk.Toplevel(root, bg=main_bg)
    new_wind.title(f"{type_flange}")
    new_wind.geometry("400x250")
    new_wind.grid_columnconfigure(0, weight=1)
    new_wind.iconphoto(False, icon)
    
    unique_label_style("")
    type_flange_lable = ttk.Label(new_wind, text=f"Задайте толщину основного фланца", width=40, style=".TLabel")
    type_flange_lable.grid(row=0, column=0, sticky="ns", pady=(40,0))
    
    unique_entry_style("inp_thickness")
    inp_thickness = ttk.Entry(new_wind, textvariable=inputed_thickness,  width=20, style="inp_thickness.TEntry")
    inp_thickness.grid(row=1, column=0,sticky="ns", pady=(5))
    inputed_thickness.trace_add("write", lambda *args: check_value(inputed_thickness, "inp_thickness.TEntry", conf_butt))
    
    unique_button_style("conf_butt")
    conf_butt = ttk.Button(new_wind, text="Подтвердить",  width=20, style="conf_butt.TButton", command=new_wind.destroy, state="disabled")
    conf_butt.grid(row=2, column=0,sticky="ns")
    
    root.wait_window(new_wind)
    
    return inputed_thickness.get() 
        
#=========================================== Расчёт по ГОСТу ===========================================
def gost_counting(inp_dict):
    flange_connect = inp_dict["connection_type"]
    is_obtur = inp_dict["is_obtur"]
    DN = inp_dict["DN"]
    PN = inp_dict["PN"]
    flange_type = inp_dict["flange_type"]
    execution = inp_dict["execution"]     
    type_gasket = inp_dict["type_gasket"]
    gasket = get_gasket_thikness(execution, type_gasket, DN)
    
    # Переменные для данных по фланцам 
    surface_dimension = load_string_data(surface_flange_data, DN, PN)
    dimensions = load_flange_data(DN, PN, flange_type) 
    main_flange_dimensions = load_string_data(b1_data, DN, PN)
        
    if dimensions.empty or dimensions is None:
        answer = messagebox.showerror("Ненормируемый ответный фланец!", "Согласно ГОСТ33259 отсутсвует ОТВЕТНЫЙ фланец по введенным DN PN!!!\n")
        return None, None, None
        
    elif main_flange_dimensions.empty:
        answer = messagebox.askyesno("Ненормируемый фланец", "Отсутсвует 21 - тип фланца по введеным данным согласно ГОСТ33259!!!\n Необходимо задать значение толщины основного фланца")
        if answer:
            b1_thickness = inp_flange_thickness(type_flange = "Толщина основного фланца")
            
            if b1_thickness == '' or b1_thickness == None:
                return None, None, None
            else:
                # Добавление в df основного фланца b1_thickness
                main_flange_dimensions['b1'] = [int(b1_thickness)]
        else:
            return None, None, None
            
    build_length = load_build_length(DN, PN, flange_connect)
    if build_length == "":
        return None, None, None
    
    obturator_thickness = get_obturator_thickness(DN, PN, is_obtur, execution, obtur_data)
    if obturator_thickness == "":
        return None, None, None
            
    # Шаг и диаметр резьбы
    step, bolt_diameter = step_and_thread(dimensions)
    
    report_data = stud_length(dimensions, surface_dimension, 
                main_flange_dimensions, bolt_diameter, step, gasket, execution, 
                DN, PN, flange_connect, build_length, obturator_thickness)
    
    if report_data == None:
        return None, None, None
    elif report_data == "Не нормируемые значнеия h, h1, h2 для исп. EF, при заданных DN и PN":
        messagebox.showerror("Ошибка", "Не нормируемые значнеия h, h1, h2 для исп. EF, при заданных DN и PN")
        return None, None, None
    
    elif report_data  == "Отсутствует значение для толщины ОСНОВНОГО фланца по ГОСТ33259!":
        answer = messagebox.askyesno("Ненормируемый фланец", "Отсутсвует 21 - тип фланца по введеным данным согласно ГОСТ33259!!!\n Необходимо задать значение толщины основного фланца")
        if answer:
            b1_thickness = inp_flange_thickness(type_flange = "Толщина основного фланца")
            
            if b1_thickness == '' or b1_thickness == None:
                return None, None, None
            else:
                # Добавление в df основного фланца b1_thickness
                main_flange_dimensions['b1'] = [int(b1_thickness)]
            # Попытка рассчитаь с введённой толщиной основого фланца
            report_data = stud_length(dimensions, surface_dimension, 
                main_flange_dimensions, bolt_diameter, step, gasket, execution, 
                DN, PN, flange_connect, build_length, obturator_thickness) 
            if report_data  == "Отсутствует значение для толщины ОТВЕТНОГО фланца по ГОСТ33259!":
                answer = messagebox.showerror("Ненормируемый ответный фланец!", "Согласно ГОСТ33259 отсутсвует ОТВЕТНЫЙ фланец по введенным DN PN!!!\n")
        else:
            return None, None, None
    
    report_data.update({'flange_type': flange_type, 'bolt_diameter': "М"+str(bolt_diameter)})
    
    report_text = get_report_text(report_data, is_obtur, obturator_thickness, DN, PN, execution)
    
    return surface_dimension, dimensions, report_text
    # Отладочный вывод
    #print(f" build_length: {build_length}\n obturator_thickness: {obturator_thickness}\n {dimensions}\n{main_flange_dimensions}" )
    #print(report_data)
     
#=========================================== Расчёт по ASME ===========================================
def asme_counting(inp_dict):
    flange_connect = inp_dict["connection_type"]
    is_obtur = inp_dict["is_obtur"]
    DN = inp_dict["DN"]
    PN = inp_dict["PN"]
    flange_type = inp_dict["flange_type"]
    execution = inp_dict["execution"] 
    type_gasket = inp_dict["type_gasket"]
    gasket = get_gasket_thikness(execution, type_gasket, DN)
    
    build_length = load_build_length(DN, PN, flange_connect)
    if build_length == "":
        return None, None
    
    obturator_thickness = get_obturator_thickness_ASME(DN, PN, is_obtur, execution, obtur_data)
    if obturator_thickness == "":
        return None, None

        # Переменные для данных по фланцам 
    dimensions = ASME_get_flange_dimensions(DN, PN, flange_type)
    if dimensions is None or dimensions.empty or dimensions[['C','FORI_HOLES','N_FORI_FORI']].isna().any(axis=1).any():
        answer = messagebox.showerror("Ненормируемый ответный фланец!", "Согласно ASMEb16.5 отсутсвует ответный фланец по введенным DN PN!!!\n")
        return None, None
    
    # Данные для отчёта
    report_data = asme_stud_length_counting(dimensions, DN, PN, flange_type, execution, flange_connect, obturator_thickness, build_length, gasket)
    
    report_text = get_report_text(report_data, is_obtur, obturator_thickness, DN, PN, execution, )
    
    return dimensions, report_text

    
def get_report_text(data, is_obtur, obtur_thickness, DN, PN, execution, ):
    
    if is_obtur == '1':
        text = (
                f"Тип соединения:{execution}\n"
                f"Тип фланца:{data['flange_type']}\n"
                f"DN:{DN}\n"
                f"PN:{PN}\n"
                f"Шпилька удлинённая: {data['bolt_diameter']}X{stud_round(data['length'])}\n"
                f"Количество удлинённых шпилек: {data['num_studs']}\n"
                f"Шпилька: {data['bolt_diameter']}X{(stud_round(data['length'] - obtur_thickness - data['num_studs']/2))}\n"
                f"Количество шпилек: {data['num_studs']} \n"
                f"Гайка: {data['bolt_diameter']}\n"
                f"Количество гаек: {data['num_studs']*2}\n"
                f"Толщина прокладки: {data['gasket']}")
        return str(text)
    
    else:
        text = ( 
                f"Тип соединения:{execution}\n"
                f"Тип фланца:{data['flange_type']}\n"
                f"DN:{DN}\n"
                f"PN:{PN}\n"
                f"Шпилька: {data['bolt_diameter']}X{stud_round(data['length'])}\n"
                f"Количество шпилек: {data['num_studs']*2}\n"
                f"Гайка: {data['bolt_diameter']}\n"
                f"Количество гаек: {data['num_studs']*4}\n"
                f"Толщина прокладки: {data['gasket']}")
        return str(text)

# Ф-я для создания Exel-таблицы для отчета
def execel_report(report_list):

    # Заголовки
    headers = ['Тип фланца', 'Тип соединения', 'DN', 'PN', 'Шпилька удлинённая', 'Количество удлинённых шпилек', 'Шпилька', 'Количество шпилек', 'Гайка', 'Количество гаек', 'Толщина прокладки']

    #Список для таблицы
    table_list = []
    
    # Создание словаря 
    for lst in report_list:
        report_dict = {}
        el_lst = lst.split('\n')
        for el in el_lst:
            el = el.split(":")
            report_dict.update({el[0]: el[1]})
        table_list.append(report_dict)
        
    wb = Workbook()
    # Объект рабочего листа
    ws = wb.active
    ws.title = "Отчет"
    
    # Значение последней строки в таблице
    last_row = 0
    # Шапка
    ws["A1"] = "№"
    for i, head in enumerate(headers, start=2):
        ws.cell(row=1, column=i).value = head
    
    for i, v in enumerate(table_list, start=2):
        ws.cell(row=i, column=1).value = i-1
        for key_idx, (key, val) in enumerate(v.items(), start=2):
            for h_i, head in enumerate(headers, start=2):
                if key == head :
                    ws.cell(row=i, column=h_i).value = val
                    last_row = i+1
                    break
                else: continue
                
    # Надпись "Итого"  
    ws.cell(row = last_row, column=1).value = "Итого"
    
    # Сбор всех значений
    headers = [cell.value for cell in ws[1]]
    
#============================================== Ф-и для формирования значений для вывода =================================================
    #ф-я для вытаскивания всех наименований шпилек
    def get_val_of_head(head_idx):
        # теперь читаем значения из этого столбца
        values = []
        for i, row in enumerate(ws.iter_rows(min_row=2, min_col=head_idx, max_col=head_idx, values_only=True), start=1):
            if row[0] is not None:
                values.append(row[0])
        return values
    
    # Ф-я для вывода в таблицу шпилек
    def set_val_in_table(studs_dict, last_row, inp_column):  
        if dict(studs_dict) != {}:
            for i, (key, val) in enumerate(studs_dict.items(), start=1):
                ws.cell(row=last_row + i, column=inp_column).value = key
                ws.cell(row=last_row + i, column=inp_column+1).value = val
                last_row = last_row
            return last_row + i 
        else: return last_row
    
    # Ф-я для вывода итоговых значений гаек и шпилек    
    def total_in_table(studs_dict, last_row, inp_column):  
        if dict(studs_dict) != {}:
            for i, (key, val) in enumerate(studs_dict.items(), start=1):
                ws.cell(row=last_row + i, column=inp_column).value = key
                ws.cell(row=last_row + i, column=inp_column+2).value = val
                last_row = last_row
            return last_row + i 
        else: return last_row
        
    # Ф-я для формирования итоговых значений для таблицы - суммарное значение каждой шпильки
    def rep_dict(name, count):
        values = count
        for i, (key, val) in enumerate(name.items(), start=0):
            count = float(values[i])
            name[key] = val * count
        
        return name
    
    # Ф-я для подсчёта количества шпилек
    def sum_studs(inp_dict, inp_list):
        for idx, (k, v) in enumerate(inp_dict.items(), start=0): 
            if idx==v+1:
                continue
            else:
                del inp_list[idx+1:idx+v]
        
        return inp_list
    
    # Ф-я для подсчёта количества шпилек
    def sum_nut(inp_dict, inp_list):
        #uniq_dict = dict(Counter(inp_list))
        for idx, (k, v) in enumerate(inp_dict.items(), start=0): 
            if idx==v+1:
                continue
            else:
                del inp_list[idx+1:idx+v]
        return inp_list
    
    # Ф-я подсчета суммарных значений
    def total(last_row, col_index):
        total = 0
        for row in ws.iter_rows(min_row=last_row, min_col=col_index, max_col=col_index):
            for cell in row:
                if isinstance(cell.value, (int,float)):
                    total += cell.value
        return total
#============================================== Ф-и для формирования вывода значений для вывода =================================================    
  
    # Надпись "Шпильки"  
    beg_row = last_row+1
    ws.cell(row = last_row, column=1).value = "Шпильки" 
    
    targ_column = "Шпилька"
    col_idx = headers.index(targ_column) + 1  # +1 потому что индексация с 1
    vals_studs = get_val_of_head(col_idx)
    uniq_tuple = Counter(vals_studs)
    uniq_tuple = Counter(dict.fromkeys(vals_studs, 0)) + uniq_tuple
    
    targ_column= "Количество шпилек"
    col_idx = headers.index(targ_column)
    count_studs = get_val_of_head(col_idx+1)
    count_studs = sum_studs(uniq_tuple, count_studs)
            
    targ_column = "Шпилька удлинённая"
    col_idx = headers.index(targ_column) + 1  # +1 потому что индексация с 1
    vals_long_studs = get_val_of_head(col_idx)
    uniq_long_tuple = Counter(vals_long_studs)
    uniq_long_tuple = Counter(dict.fromkeys(vals_long_studs, 0)) + uniq_long_tuple
    
    targ_column = "Количество удлинённых шпилек"
    col_idx = headers.index(targ_column)
    count_long_studs = get_val_of_head(col_idx+1)
    count_long_studs = sum_studs(uniq_long_tuple, count_long_studs)

    studs_dict = rep_dict(uniq_tuple, count_studs)
    long_studs_dict = rep_dict(uniq_long_tuple, count_long_studs)
    
    last_row = set_val_in_table(long_studs_dict, last_row, 1)
    last_row = set_val_in_table(studs_dict, last_row, 1)
    
    # Надпись "Гайки"  
    last_nut_row = beg_row-1
    ws.cell(row = last_nut_row , column=3).value = "Гайки"
    
    targ_column = "Гайка"
    col_idx = headers.index(targ_column) + 1 
    nut = get_val_of_head(col_idx)
    #nut.reverse()
    uniq_nut = Counter(nut)
    uniq_nut = Counter(dict.fromkeys(nut, 0)) + uniq_nut
    
    targ_column = "Количество гаек"
    col_idx = headers.index(targ_column) + 1 
    nut_count = get_val_of_head(col_idx)
    count_nut = sum_nut(uniq_nut, nut_count)
    
    nut_dict = rep_dict(uniq_nut, count_nut)
    last_nut_row = set_val_in_table(nut_dict,  last_nut_row, 3)
    
    # Надпись "Итого"  
    ws.cell(row = last_row+1, column=1).value = "Итого"
    studs_total = total(beg_row, 2)
    nut_total = total(beg_row, 4)
    result = {studs_total: nut_total}
    
    last_row = total_in_table(result, last_row, 2)

    # Путь для временного файла
    temp_save_path = r'C:\Users\1\AppData\Local\Temp\\'
    
    fd, temp_save_path = tempfile.mkstemp(suffix=".xlsx", prefix=f"Report")
    os.close(fd)
    
    # сохранение временного файла в 'C:\Users\1\AppData\Local\Temp\Report***.xlsx'
    wb.save(temp_save_path)
    
    if platform.system() == "Windows":
        os.startfile(temp_save_path)
        
    excel = win32com.client.Dispatch("Excel.Application")
    excel.Visible = True

    # Ф-я для удаления временного файла, если его закрывают в самом Excel'e
    def check_close():
        try:
            # важно для корректной работы COM-помпы
            pythoncom.PumpWaitingMessages()

            # Собираем список ПОЛНЫХ путей открытых книг в этом инстансе Excel
            open_fullnames = []
            try:
                for w in excel.Workbooks:
                    try:
                        open_fullnames.append(w.FullName.lower())
                    except Exception:
                        # бывает, что отдельная книга уже «умирает» — пропускаем
                        pass
            except Exception as e:
                # если сам excel.Workbooks не доступен — просто попробуем удалить файл ниже
                print("Workbooks enumeration error:", e)

            # Если нашей книги нет в данном инстансе Excel — пробуем удалить файл.
            # (Если книга всё ещё открыта в ДРУГОМ процессе Excel, удаление даст PermissionError.)
            if temp_save_path not in open_fullnames:
                if os.path.exists(temp_save_path):
                    try:
                        os.remove(temp_save_path)
                        print(f"Удалён временный файл: {temp_save_path}")
                        return  # Готово, больше не планируем проверок
                    except PermissionError:
                        # Файл ещё залочен (возможно другим процессом Excel) — подождём и попробуем снова
                        pass
                else:
                    # Файла уже нет — тоже выходим
                    return

        except Exception as e:
            # Не скрываем ошибку полностью — выводим в консоль для диагностики
            print("monitor error:", e)

        # Планируем следующую проверку (реально раз в секунду)
        root.after(1000, check_close)

    # Первый запуск через 1 секунду
    root.after(1000, check_close)
    
    # Ф-я удаление временного файла, если закрвается главное окно
    def on_close(excel_app):
        
        # Поиск книги temp_save_path в Excel
        for w in excel.Workbooks:
            try:
                if w.FullName.lower() == temp_save_path.lower():
                    w.Close(SaveChanges=False)  # закрываем книгу без сохранения
                    print("Книга Excel закрыта")
            except Exception:
                pass
            
        try:
            if excel_app.Workbooks.Count == 0:
                excel_app.Quit()
        except Exception:
            # Если свойство недоступно, всё равно попробуем Quit
            try:
                excel_app.Quit()
            except Exception:
                pass
        
        # Удаление временного файла
        try:
            if os.path.exists(temp_save_path):
                os.remove(temp_save_path)
                print("Удалён временный файл при закрытии окна")
        except PermissionError:
            print("Файл занят, не удалось удалить при закрытии окна")
        finally:
            root.destroy() 
    # закрытие главного окна    
    root.protocol("WM_DELETE_WINDOW", lambda *agrs: on_close(excel))

# Ф-я создание словаря для отчета
def update_dict(inp_dict):
    
    def ft_text(flange_type, standart):
        match flange_type, standart:
            case '1', '1':
                return "Тип-01"
            
            case '11', '1':
                return "Тип-11"
            
            case '1', '2':
                return "Slip-On"
            
            case '2', '2':
                return "Welding neck"
    
    def gasket_text(gasket_type, standart):
        match gasket_type, standart:
            case 'None', '1':
                return "Прокладка овального сечения"
            
            case 'None', '2':
                return "Прокладка 8-ми угольного сечения"
            
            case '1', _:
                return "ПОН"
            
            case '2', _:
                return "СНП"
                
    new_dict = {"Тип присоединения":"Фланцевый" if inp_dict['connection_type'] == '1' else "Межфланцевый", 
            "Наличие обтюратора":"Есть" if inp_dict['is_obtur'] == '1' else "Отсутсвует", 
            "Стандарт":"ГОСТ33529"if inp_dict['standart'] == '1' else "ASMEb16.05", 
            "Тип фланца": ft_text(inp_dict['flange_type'], inp_dict['standart']) , 
            "Тип исполения":inp_dict['execution'], 
            "DN":inp_dict['DN'], 
            "PN":inp_dict['PN'], 
            "Тип прокладки":gasket_text(inp_dict['type_gasket'], inp_dict['standart']) 
        }
    
    return new_dict

#====================================================================================================================================================================================
################################################################## Набор функций для опредления строительный длины ##################################################################
#====================================================================================================================================================================================
# Ф-я получения стороительной длины. Желает пользователь сам ввести знчение сторительной длины или взять по ГОСТУ 
def load_build_length(DN, PN, flange_connect):
     
    build_length = tk.StringVar(value="")

    # Проверка на тип тип фланцевого присоединения
    if flange_connect == '1':
        return
    
    # Создаём новое окно поверх главного
    dialog = tk.Toplevel(root, bg=main_bg)
    dialog.title("Строительная длина")
    dialog.geometry("400x250")    
    dialog.iconphoto(False, icon)

    # запрещаем работать с основным окном, пока это открыто
    dialog.grab_set()

    # Настроим, чтобы колонки растягивались
    dialog.grid_columnconfigure(0, weight=1)
    dialog.grid_columnconfigure(1, weight=1)
    
    dialog.grid_rowconfigure(0, weight=1)
    dialog.grid_rowconfigure(1, weight=2) 
    
    
    unique_label_style("")
    ttk.Label(dialog, text="Выберите способ опредления строительной длины", style=".TLabel").grid(row=0, column=0, columnspan=2, sticky="ns", pady=(50,5))
    
    unique_button_style("manual_butt")
    
    manual_butt = ttk.Button(dialog, text="Ввести значение", width=24, command=lambda: entry_build_length(dialog, build_length), style="manual_butt.TButton")
    manual_butt.grid(row=1, column=0, sticky="e", pady=(1,100))
    
    auto_butt = ttk.Button(dialog, text="Подобрать по ГОСТу28908-91", width=24, command=lambda: (get_build_length(dialog, DN, PN, build_length)), style="manual_butt.TButton")
    auto_butt.grid(row=1, column=1, sticky="w", pady=(1,100))

    back_butt = ttk.Button(dialog, text="Назад", width=18, command=dialog.destroy , style="manual_butt.TButton")
    back_butt.grid(row=2, column=0, sticky="sw", padx=1, pady=1)
    
    root.wait_window(dialog)
    
    return build_length.get()
    
# Ф-я для окна ввода строительной длины
def entry_build_length(dialog, build_length):
    def confirm(val):
        build_length.set(val.get())
        dialog.destroy()
    
    def out():
        build_length.set("")
        inp_window.destroy()
    
    inp_window = tk.Toplevel(dialog, bg=main_bg)
    inp_window.title("Ввод значения")
    inp_window.geometry("400x250") 
    inp_window.iconphoto(False, icon)
    
    inp_window.grid_columnconfigure(0, weight=1)
    #inp_window.grid_rowconfigure(0, weight=1)
    inp_window.grab_set()
    
    val_build_length = tk.StringVar(value="")
    
    unique_label_style("")
    ttk.Label(inp_window, text="Введите значение\nстроительной длины", width=20, style=".TLabel").grid(row=0, column=0, sticky="ns", pady=(25, 0))
    
    unique_entry_style("build_length_entry")
    build_length_entry = ttk.Entry(inp_window, textvariable=val_build_length, width=20, style="build_length_entry.TEntry")
    build_length_entry.grid(row=1, column=0, sticky="n")
    
    # Кнопка подтверждения ввода
    unique_button_style("conf_butt")
    conf_butt = ttk.Button(inp_window, text="Подтвердить", width=12, command=lambda *agrs: confirm(val_build_length), style="conf_butt.TButton", state="disabled")
    conf_butt.grid(row=2, column=0, sticky="ns", pady=10)
    # Кнопка отмены
    unique_button_style("back_butt")
    back_butt = ttk.Button(inp_window, text="Назад", width=12, command=out , style="back_butt.TButton")
    back_butt.grid(row=3, column=0, sticky="nw", padx=1, pady=1)
    
    # подписка на изменения переменной в поле
    val_build_length.trace_add("write", lambda *args: check_value(val_build_length, "build_length_entry.TEntry", conf_butt))
    
    # Принять ввод по клавише
    inp_window.bind("<Return>", lambda e: conf_butt.invoke())
    
    dialog.wait_window(inp_window)
    
    return build_length
        
# Ф-я для получения строит. длины из таблицы 4 ГОСТ28908-91
def get_build_length(dialog, DN, PN, build_length):    
    
    heads = build_lengths_data.columns.to_list()
    for i in heads: 
        if i == 'DN':
            continue
        elif '-' in i:
            borders = (i.replace('PN','').split('-'))
            if  int(PN.replace('PN','')) >= int(borders[0]) and float(PN.replace('PN','')) <= int(borders[1]):
                idx = heads.index(i)
                break
            else:
                idx = heads.index(i)
                            
        else:        
            if round(float(i.replace('PN','')), 0) < float(PN.replace('PN','')):
                continue
            else:
                idx = heads.index(i)
                break
            
    match idx:
        case 1:
            heads = heads[1:4]
            build_length = until_PN16(dialog, heads, DN, build_length)
            return build_length
        case _:
            build_length = after_PN16(dialog, idx, heads, DN, build_length)
            return build_length

# Ф-я для нахождения строительной длины для PN до 16 по рядам
def until_PN16(dialog, heads_list, DN, build_length):
    
    # Ф-я нажатия кнопки из окна выбора ряда для строи. длины
    def row_click(value):
        build_length.set(value)
    
    # значения для каждого ряда
    length1 = (build_lengths_data.loc[build_lengths_data['DN'] == DN.replace('DN',''), heads_list[0]])#.values[0])
    length2 = (build_lengths_data.loc[build_lengths_data['DN'] == DN.replace('DN',''), heads_list[1]])
    length3 = (build_lengths_data.loc[build_lengths_data['DN'] == DN.replace('DN',''), heads_list[2]])

    if length1.empty and length2.empty and length3.empty:
        
        new_wind = tk.Toplevel(dialog, bg=main_bg)
        new_wind.title("Не нормируется ГОСТом")
        new_wind.geometry("400x200")
        new_wind.iconphoto(False, icon)

        new_wind.grid_columnconfigure(0, weight=1)
        new_wind.grab_set()
        
        unique_label_style("")
        ttk.Label(new_wind, text="Отсутствуют значения согласно ГОСТ28908-91\nЖелаете ввести строительную длину?", width=20, style="TLabel").grid(row=0, column=0, columnspan=2, sticky="nsew", pady=10)
        
        unique_button_style("")
        inp_butt = ttk.Button(new_wind, text="Ввести значение", width=20, command=lambda: entry_build_length(dialog, build_length), style=".TButton")
        inp_butt.grid(row=1, column=1, sticky="nsew", pady=10)
        
        back_butt = ttk.Button(new_wind, text="Назад", width=20, pady=10, command=new_wind.destroy, style=".TButton")
        back_butt.grid(row=1, column=0, sticky="nsew", pady=10)
        
        dialog.wait_window(new_wind)
        
    else:
        # Конкретные значения для каждого ряда
        length1 = tk.StringVar(value=str(length1.iloc[0])) 
        length2 = tk.StringVar(value=str(length2.iloc[0]))
        length3 = tk.StringVar(value=str(length3.iloc[0]))
        
        new_wind = tk.Toplevel(dialog, bg=main_bg)
        new_wind.title("До 16PN")
        new_wind.geometry("450x200")
        new_wind.iconphoto(False, icon)

        new_wind.grid_columnconfigure(0, weight=1)
        new_wind.grid_columnconfigure(1, weight=1)
        new_wind.grid_columnconfigure(2, weight=1)
        
        new_wind.grid_rowconfigure(0, weight=3)
        new_wind.grid_rowconfigure(1, weight=1)
    
        new_wind.grab_set()
        
        unique_label_style("row_label")
        row_label = ttk.Label(new_wind, text="Для PN до 16Бар необходимо выбрать ряд\nсогласно таблице 4 ГОСТ28908-91.\nВыберите номер ряда", width=50, style="row_label.TLabel")
        row_label.grid(row=0,column=0, columnspan=3, sticky="ns")
        
        # ф-я блокирвания кнопки ряда, если значения нет
        def block_row_butt(length, butt):
            if length.get() == 'nan':
                butt.configure(state="disabled")
            else:
                butt.configure(state="normal")
                    
        unique_button_style("rows_butt")
        row_1_butt = ttk.Button(new_wind, text=(f"Ряд 1\n({length1.get()})"), width=10, command=lambda: (row_click(length1.get()), dialog.destroy()), style="rows_butt.TButton")
        row_1_butt.grid(row=1,column=0, sticky="nsew")
        row_2_butt = ttk.Button(new_wind, text=(f"Ряд 2\n({length2.get()})"), width=10, command=lambda:(row_click(length2.get()), dialog.destroy()), style="rows_butt.TButton")
        row_2_butt.grid(row=1,column=1, sticky="nsew")
        row_3_butt = ttk.Button(new_wind, text=(f"Ряд 3\n({length3.get()})"), width=10, command=lambda: (row_click(length3.get()), dialog.destroy()), style="rows_butt.TButton")
        row_3_butt.grid(row=1,column=2, sticky="nsew")  
        
        # Проверка кнопок
        block_row_butt(length1, row_1_butt)
        block_row_butt(length2, row_2_butt)
        block_row_butt(length3, row_3_butt)
            
        unique_button_style("back_butt")    
        back_butt = ttk.Button(new_wind, text="Назад", width=18, command=new_wind.destroy, style="back_butt.TButton")
        back_butt.grid(row=2, column=0, pady=20)

        # Остановка выполения кода, для ожидания действий пользователя в окне
        dialog.wait_window(new_wind)
        
        return build_length.get()
       
# Ф-я для нахождения строительной длины для PN более 16
def after_PN16(dialog, idx, heads_list, DN, build_length):
   
    # Ф-я нажатия кнопки из окна выбора ряда для строи. длины
    def yes_click(value):
        build_length.set(value)
   
    inp_window = tk.Toplevel(dialog, bg=main_bg)
    inp_window.title("До 16PN")
    inp_window.geometry("400x200")
    inp_window.iconphoto(False, icon)

    inp_window.grid_columnconfigure(0, weight=1)
    inp_window.grab_set()
    
    length = (build_lengths_data.loc[build_lengths_data['DN'] == DN.replace('DN', ''), heads_list[idx]]) 
    
    if not length.empty and not length.isna:
        
        length = length.iloc[0]
        
        unique_label_style("ask_label")
        ask_label = ttk.Label(inp_window, text=f"Согласно ГОСТ28908-91 \nпо заданным данным найдена строительная длина:\nL = {length}.\nПодтверждаете указанную длину?", width=50, style="ask_label.TLabel")
        ask_label.grid(row=0, column=0, columnspan=2, sticky="nsew")
        
        unique_button_style("yes_butt")
        yes_butt = ttk.Button(inp_window, text='Да', width=20, command=lambda: (yes_click(length), inp_window.destroy()), style="yes_butt.TButton")
        yes_butt.grid(row=1, column=0, pady=10)
        
        unique_button_style("no_butt")
        no_butt = ttk.Button(inp_window, text='Нет', width=20, command=inp_window.destroy, style="no_butt.TButton")
        no_butt.grid(row=1, column=1, pady=10)
        
        dialog.wait_window(inp_window)

        return build_length.get()
    
    else:
        unique_label_style("ask_label")
        ask_label = ttk.Label(inp_window, text=f"В ГОСТ28908-91 в таблице 4 отсутствует строительбная длина по введенным,\nВведите собственную строительную длину:", width=50, style="ask_label.TLabel")
        ask_label.grid(row=0, column=0, columnspan=2, sticky="nsew")
        
        unique_entry_style("L_entry")
        L_entry = ttk.Entry(inp_window, textvariable=build_length, width=20, style= "L_entry.TEntry")
        L_entry.grid(row=1, column=0, sticky="ns", pady=10)

        unique_button_style("conf_butt")
        conf_butt = ttk.Button(inp_window, text='Принять', width=30, command=dialog.destroy, style="conf_butt.TButton")
        conf_butt.grid(row=2, column=0, columnspan=2, pady=10)

        dialog.wait_window(inp_window)
        
        return build_length.get()
    
#====================================================================================================================================================================================
################################################################## Набор функций для опредления толщины обтюратора ##################################################################
#====================================================================================================================================================================================
# Ф-я для определения толщины обтюратора
def get_obturator_thickness(DN, PN, is_obturator, execution, df_list):
    
    # Ф-я для вызова окна при условии, что есть обтюратор
    def has_obture(thickness):
        
        def confirm():
            nonlocal thickness, dialog
            dialog.destroy()
        
        def out():
            nonlocal thickness, dialog
            dialog.destroy()
            thickness = None
           
        dialog = tk.Toplevel(root, bg=main_bg)
        dialog.title("Толщина обтюратора")
        dialog.geometry("400x250")
        dialog.iconphoto(False, icon)
        
        # Растягивание колонок сетки(grid) виджетов по всему совбодному пространству
        dialog.grid_columnconfigure(0, weight=1)
        
        unique_label_style("thickness_label")
        thickness_label = ttk.Label(dialog, text=f"Согласно АТК26-18-5-93 был найден \nобтюратор с толщиной: {thickness}", width=20, style="thickness_label.TLabel")
        thickness_label.grid(row=1, column=0, sticky="nsew", padx=20)
        
        unique_button_style("conf_butt")
        conf_butt = ttk.Button(dialog, text="Принять", command=confirm, width=15, style="conf_butt.TButton")
        conf_butt.grid(row=2, column=0, sticky="nsew", padx=20) 
        
        unique_button_style("back_butt")
        conf_butt = ttk.Button(dialog, text="Назад", command=out, width=15, style="back_butt.TButton")
        conf_butt.grid(row=3, column=0, sticky="ns", padx=20, pady=(10,10)) 
        
        root.wait_window(dialog)
        
        return thickness
    
    # Ф-я для вызова окна при условии, что не был найден обтюратор
    def if_obutur_empty():
        
        def confirm():
            nonlocal obtur_thickness, dialog
            obtur_thickness = obtur_thickness.get()
            dialog.destroy()
        
        def out():
            nonlocal obtur_thickness, dialog
            obtur_thickness = ""
            dialog.destroy()
        
        # Создаём новое окно поверх главного
        dialog = tk.Toplevel(root, bg=main_bg)
        dialog.title("Толщина обтюратора")
        dialog.geometry("400x250")
        dialog.iconphoto(False, icon)
        
        dialog.grid_columnconfigure(0, weight=1)
        dialog.grid_columnconfigure(1, weight=1)
        dialog.grid_columnconfigure(2, weight=1)
        ttk.Label(dialog).grid(column=2)
        
        unique_label_style("obtur")
        empy_obtur_label = ttk.Label(dialog, text="Не удалось найти нормируемый по АТК26-18-5-93 обтюратор.\nВведите толщину своего обтюратора", width=80, style="obtur.TLabel")
        empy_obtur_label.grid(row=0, column=0, columnspan=3, sticky="nsew")
        
        thickness_label = ttk.Label(dialog, text="Толщина обтюратора:", width=15, style="obtur.TLabel")
        thickness_label.grid(row=1, column=0, sticky="nsew", padx=(0))
        
        unique_entry_style("input_entry")
        input_entry = ttk.Entry(dialog, textvariable=obtur_thickness, width=15, style="input_entry.TEntry")
        input_entry.grid(row=1, column=1, sticky="w", padx=0)
        
        unique_button_style("conf_butt")
        conf_butt = ttk.Button(dialog, text="Принять", command=confirm, width=15, style="conf_butt.TButton", state="disabled")
        conf_butt.grid(row=2, column=1, sticky="w")
         
        unique_button_style("back_butt")
        back_but = ttk.Button(dialog, text="назад", command=out, width=15, style="back_butt.TButton", state="normal")
        back_but.grid(row=3, column=0, sticky="sw") 
        
        obtur_thickness.trace_add("write", lambda *args: check_value(obtur_thickness, "input_entry.TEntry", conf_butt) )
        
        root.wait_window(dialog)
        
        return obtur_thickness
    
    # Толщина обтюратора
    obtur_thickness = tk.StringVar(value="")
    
    if is_obturator == '1':
        
        headers = ['B', 'EF', 'J']
        
        merged_table = get_merged_table(df_list, headers)
        
        if execution in headers[1]:
            execution = headers[1]
            execut_table =  merged_table.xs(execution, level=0, axis=1)
            
            obturator = execut_table[(execut_table[('PN')] == PN.replace('PN', '')) 
                                    & (execut_table[('DN')] == DN.replace('DN', ''))]
            
            # Вызов окна, если не найден обтюратор по АТК
            if obturator.empty:
                obtur_thickness = if_obutur_empty()
                
                if obtur_thickness == "":
                    return ""
                
                return int(obtur_thickness)

            else:
                obturator = obturator.rename(index={obturator.index[0]: 0})
                b1_thickness, h1, h2  = int(obturator.loc[0,'b']),int(obturator.loc[0, 'h1']), int(obturator.loc[0, 'h2'])
                
                # Итоговая толщина обтюратора с исполнением 'EF'
                thickness = b1_thickness + h2 - h1    

                thickness = has_obture(thickness)
                if thickness == None:
                    return ""
                
                return int(thickness)
            
        else:
            execut_table =  merged_table.xs(execution, level=0, axis=1)
            data_string = execut_table[(execut_table[('PN')] == PN.replace('PN', '')) 
                                        & (execut_table[('DN')] == DN.replace('DN', ''))].reset_index(drop=True)
            
            if data_string.empty:
                obtur_thickness = if_obutur_empty()
                
                if obtur_thickness == "":
                    return ""
                
                return int(obtur_thickness)
            
            else:
                data_string.index = [0]    
            # Значение длины обтюратора
            obturator = data_string.loc[0, 'b']
            
            if pd.isna(obturator) or obturator == None :
                obtur_thickness = if_obutur_empty()
                
                if obtur_thickness == "":
                    return ""
                
                return obtur_thickness  
                   
            else:  
                thickness = has_obture(obturator)
                if thickness == None:
                    return ""
                
                return int(thickness)
   
# Ф-я для определения толщины обтюратора по ASME
def get_obturator_thickness_ASME(DN, PN, is_obturator, execution, df_list):
    
    if execution == 'RF':
        execution = 'B'
        thikness = get_obturator_thickness(DN, PN, is_obturator, execution, df_list)
        return thikness
    
    elif execution == 'RTJ':
        execution = 'J'
        thikness = get_obturator_thickness(DN, PN, is_obturator, execution, df_list)
        return thikness
