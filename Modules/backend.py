import tkinter as tk
from tkinter import ttk
import os
import sys
import signal
import pandas as pd
import numpy as np
from tkinter import messagebox
from PIL import Image, ImageTk, ImageOps, ImageFilter
import logging

logger = logging.getLogger("logger")

# Путь к данным
global data_base_path
data_base_path = r"C:\Users\1\Desktop\Flanges(dev)\Stud_project(dev)\DataBase"

#=================================================== Общие функции ===================================================
def get_resource_path(relative_path, data_base_path=data_base_path):
    if getattr(sys, 'frozen', False):
        base_path = os.path.join(sys._MEIPASS, "DataBase", relative_path)
        
    else:
        base_path = os.path.join(data_base_path, relative_path)
    return base_path

def open_file_pd(path):
    logger.debug(f"path for \"open_file_pd\": {path}")
    df = pd.read_csv(path, sep=';',dtype=str ,header=0, engine='python')
    return df

# Ф-я окргуления длины шпильки до 100мм  
def stud_round(L):
    if L < 100:
        L = round(L, 2)
        if L % 10 <= 3:
            L = (L // 10) * 10 
        elif L % 10 > 3:
            delta = (5 - (L % 5)) / 10
            L = round((L / 10 + delta) * 10)  
     
    else:    
        # Правило округления для шпилек от 100мм включ.    
        L = round(L,2)
        if L % 10 <= 3:
            L = (L // 10) * 10 
        elif L % 10 > 3:
            delta = (10 - (L % 10)) / 10
            L = round(L / 10 + delta) * 10
    
    return int(L)

# Ф-я для объединеня таблиц с созданием подзаголовков
def get_merged_table(df_list, headers):
    df_list = list([df.copy() for df in df_list])

    for idx in range(len(df_list)):
        df_list[idx].columns = pd.MultiIndex.from_product([[headers[idx]], df_list[idx].columns])
        
    merged_table = pd.concat(df_list, axis=1)
    return merged_table

# Ф-я загрузки строки из общих данных 
def load_string_data(all_data, DN, PN=None, Pres_class=None): 
    if PN is not None:                 
        data = all_data[(all_data['DN'] == DN.replace('DN', '')) 
                        & (all_data['PN'] == PN.replace('PN', ''))].reset_index(drop=True)
        
    elif Pres_class is not None:
        DN = dn_inch(DN)
        if DN is None:
            return

        data = all_data[(all_data['DN'] == DN[0]) 
                        & (all_data['Pressure_class'] == Pres_class)].reset_index(drop=True)
    
    else:
        return None

    return data     

# Ф-я для "сглаживания кратинок PNG"
def smooth(png_img):
    # Выделяем альфа-канал
    alpha = png_img.getchannel("A")

    # Применяем размытие (чем больше радиус, тем мягче края)
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=2))

    # Подменяем альфа-канал обратно
    png_img.putalpha(alpha)
    return png_img
# Ф-я загрузки картинок        
def imgs(execution, flange_type):
    gost_exec_list = ['B', 'EF', 'J']
    asme_exec_list = ['RF', 'RTJ']
    target_size = (600, 600) 
    
    # Загрузка изображений по исполнениям
    match  execution:
        case 'B':
            fl_type_path = get_resource_path(r'Картинки\ипс_B.jpg')
            pil_img = Image.open(fl_type_path)
            exec_img = propor_resize(target_size, pil_img)
            
        case 'EF':
            fl_type_path = get_resource_path(r'Картинки\ипс_EF.jpg')
            pil_img = Image.open(fl_type_path)
            exec_img = propor_resize(target_size, pil_img)
            
        case 'J':
            fl_type_path = get_resource_path(r'Картинки\ипс_J.jpg') 
            pil_img = Image.open(fl_type_path)
            exec_img = propor_resize(target_size, pil_img)
            
        case 'RF':
            fl_type_path = get_resource_path(r'Картинки\ипс_B.jpg')
            pil_img = Image.open(fl_type_path)
            exec_img = propor_resize(target_size, pil_img)
            
        case 'RTJ':
            fl_type_path = get_resource_path(r'Картинки\исп_RTJ.jpg')
            pil_img = Image.open(fl_type_path)
            exec_img = propor_resize(target_size, pil_img) 
            
        case _:
            print("Исполения: Не выполнилось ни одно условие")
            return
           
    
    # Загрузка по типам фланцев
    if execution in gost_exec_list and flange_type == '1':
        exc_path = get_resource_path(r'Картинки\тип01.jpg')
        pil_img = Image.open(exc_path)
        flange_img = propor_resize(target_size, pil_img) 
        
    elif execution in gost_exec_list and flange_type == '11':
        exc_path = get_resource_path(r'Картинки\тип11.jpg')
        pil_img = Image.open(exc_path)
        flange_img = propor_resize(target_size, pil_img) 

    elif execution in asme_exec_list and flange_type == '1':
        exc_path = get_resource_path(r'Картинки\slip_on.jpg')
        pil_img = Image.open(exc_path)
        flange_img = propor_resize(target_size, pil_img)

    elif execution in asme_exec_list and flange_type == '2':
        exc_path = get_resource_path(r'Картинки\welding_neck.jpg')
        pil_img = Image.open(exc_path)
        flange_img = propor_resize(target_size, pil_img) 

    else:
        print("Тип фланца: Не выполнилось ни одно условие")
        return
    
    return exec_img, flange_img

def propor_resize(target_size, img):

    # 1) Вписать без обрезки
    img_contained = ImageOps.contain(img, target_size, method=Image.LANCZOS)

    # 2) Фон (для PNG с прозрачностью используй "RGBA" и (0,0,0,0))
    bg = Image.new("RGBA", target_size, "#FFFFFF00")  # цвет фона подбери под тему

    # 3) Центрировать
    ox = (target_size[0] - img_contained.width) // 2
    oy = (target_size[1] - img_contained.height) // 2
    bg.paste(img_contained, (ox, oy))
    
    exec_img = ImageTk.PhotoImage(bg)
    
    return exec_img

#=================================================== Загрузка данных по таблицам ГОСТ ===================================================
# Загрузка относительных путей
surface_flange_csv = get_resource_path(r"ГОСТ33259\размеры уплотн поверх фланцев.csv")
type_01_csv = get_resource_path(r"ГОСТ33259\тип 01(UTF-8).csv")
type_11_csv = get_resource_path(r"ГОСТ33259\тип 11(UTF-8).csv")
b1_csv = get_resource_path(r"ГОСТ33259\тип 21 (b)стальных литых корпуса арматуры.csv")
studs = get_resource_path(r"ГОСТ33259\Шаг резьб(UTF-8).csv")
build_length = get_resource_path(r"ГОСТ33259\Строительные длины.csv")
obturator_B = get_resource_path(r"ГОСТ33259\Обтюратор(B).csv")
obturator_EF = get_resource_path(r"ГОСТ33259\Обтюратор(EF).csv")
obturator_J = get_resource_path(r"ГОСТ33259\Обтюратор(J).csv")


# Загрузка данных из таблиц
surface_flange_data = open_file_pd(surface_flange_csv)
type_11_data = open_file_pd(type_11_csv)
type_01_data = open_file_pd(type_01_csv)
b1_data = open_file_pd(b1_csv)
studs_data = open_file_pd(studs)
build_lengths_data = open_file_pd(build_length)

# Список таблиц по исполнениям для толщин обтюратора
obturator_B_data = open_file_pd(obturator_B)
obturator_EF_data = open_file_pd(obturator_EF)
obturator_J_data = open_file_pd(obturator_J)
obtur_data = [obturator_B_data, obturator_EF_data, obturator_J_data]

#=================================================== Загрузка данных по таблицам ASME ===================================================
# Загрузка данных по путям 
type_RF_csv = get_resource_path(r"ASME1610\Плоский фалнец(ASME).csv") #Плоский фланец
type_WELD_csv = get_resource_path(r"ASME1610\Приварной фланец.csv") #Приварной фланец
S_size = get_resource_path(r"ASME1610\ТаблицаS.csv") #S для RTJ

rtj_facings = get_resource_path(r"ASME1610\Размеры канавок.csv") #поверхность для RTJ
rtj_facings_data = open_file_pd(rtj_facings)

asme_studs = get_resource_path(r"ASME1610\Длины шпилек по ASME(UTF-8).csv") #Шпильки по ASME16.5
path_thread_pitch = get_resource_path(r"ГОСТ33259\Шаг резьб(UTF-8).csv") #Шаги для резьб
size_s = get_resource_path(r"ASME1610\ТаблицаS.csv") #Запас на прокладку - S
stud = get_resource_path(r"ASME1610\Длины шпилек по ASME(UTF-8).csv")
asme_build_length = get_resource_path(r"ASME1610\Строительные длины по ASME.csv") #Стротельные длины по ASME

################################################################################################################
# Функции для ГОСТа
################################################################################################################
    
# Ф-я для определения допусков
def get_tolerance(flange_thikness):
        # Размер на допуск
    if flange_thikness < 19:
        return 2
    elif flange_thikness >= 19 and flange_thikness < 50:
        return 3
    else:
        return 4

# Ф-я загрузки данных фланцев по типам
def load_flange_data(DN, PN, type_flange):
    if type_flange == '1':
        data_01 = load_string_data(type_01_data, DN, PN,)
        return data_01
    elif type_flange == '11':
        data_11 = load_string_data(type_11_data, DN, PN,)
        return data_11
    else:
        print("Указанный тип фланца отсутсвует")
        
# Реккурентная ф-я для h в тип 21 (b)стальных литых корпуса арматуры
def rec_b1(surface_dimension, col_idx = None ):       
    if col_idx is None: 
        col_idx = surface_dimension.columns.get_loc('h')
    try:
        h = float(surface_dimension.iloc[0, col_idx].replace(',', '.'))
        return h
    except:
        try:     
            col_idx+=1
            h = float(surface_dimension.iloc[0, col_idx].replace(',', '.'))
            return h
        except:
            return rec_b1(surface_dimension, col_idx)
        
# Ф-я определения толщины СНП-прокладки
def get_snp_gasket(DN):
    DN = int(DN.replace('DN',''))
    match DN:
        case DN if DN < 300:
            return 2.5
        case DN if DN >= 300 and DN < 600:
            return 3.5
        case DN if DN >= 600 and DN < 900:
            return 4.8
        case DN if DN >= 900:
            return 7.0

# Ф-я определния толщины прокладки
def get_gasket_thikness(execution, gasket_type, DN):
    if execution == 'J':
        return 0
    elif gasket_type == '1':
        gasket = 3
    elif gasket_type == '2':
        gasket = get_snp_gasket(DN)
    else:     
        gasket = 0
    return gasket

# Ф-я для расчёт резьбы и шага
def step_and_thread(dimensions):
    thread = (dimensions.loc[0, 'Номинальный диаметр болтов или шпилек'] 
                if not dimensions.loc[0, 'Номинальный диаметр болтов или шпилек'] != (dimensions.loc[0, 'Номинальный диаметр болтов или шпилек']) # значение nan не равно само себе 
                or not dimensions.loc[0, 'Номинальный диаметр болтов или шпилек']  
                else dimensions.loc[0, 'Номинальный диаметр болтов или шпилек,1']
                )  
    
    thread = thread.replace('M','М')
    thread_diam = studs_data[studs_data['Diam'] == str(thread)].reset_index(drop=True)
    thread_diam.index = [0]
    
    step = (thread_diam.loc[0, 'P'])
    step = float(step.replace(',', '.'))  
        
    bolt_diameter = int(thread.replace('М', ''))  
    
    return step, bolt_diameter
        
# Ф-я для расчёта длины шпильки
def stud_length(dimensions, surface_dimension, 
                main_flange_dimensions, bolt_diameter, step, gasket, execution, 
                DN, PN, interflange_connection, build_length, b1_obturator, ):
    
    # Толщина овальной прокладки
    if execution == 'J' or execution == 'RTJ':
        S = get_s_size(PN, DN.replace('DN', ''))
        if S == None:
            return 
    else: S = 0
    
    if interflange_connection == '1':    
        # Проверка ряда для основного фланца
        if pd.notna(main_flange_dimensions.loc[0, 'b1']):
            b1 = float(main_flange_dimensions.loc[0, 'b1'])
        elif pd.notna(main_flange_dimensions.loc[0].get('b1.1')):
            b1 = float(main_flange_dimensions.loc[0].get('b1.1'))
        else:
            print("Отсутствует значение для толщины ОСНОВНОГО фланца по ГОСТ33259!")
            return "Отсутствует значение для толщины ОСНОВНОГО фланца по ГОСТ33259!"
    
    # Проверка ряда для ответного фланца
    if pd.notna(dimensions.loc[0, 'b']):
        b = float(dimensions.loc[0, 'b'])
    elif pd.notna( dimensions.loc[0].get('b,1')):
        b = float(dimensions.loc[0].get('b,1'))
    else:
        print("Отсутствует значение для толщины ОТВЕТНОГО фланца по ГОСТ33259!")
        return "Отсутствует значение для толщины ОТВЕТНОГО фланца по ГОСТ33259!"
    
    # Размер на допуск
    tolerance = get_tolerance(b)
   
    # Проверка наличия значения обтюратора
    if b1_obturator is None:
        b1_obturator = 0
    else:
        S = S * 2
        gasket = gasket * 2
    
    if not pd.notna(dimensions.loc[0].get('n')):
        col_idx = dimensions.columns.get_loc('n,1')
    else:
        col_idx = dimensions.columns.get_loc('n')
    
    match int(interflange_connection):
        # Условие на Фалнец
        case 1:
            
            num_studs = int(dimensions.iloc[0, col_idx])
            
            if execution == 'EF':
                h2 = (surface_dimension.loc[0,'h2'])
                h1 = (surface_dimension.loc[0,'h1'])
                h = (surface_dimension.loc[0,'h'])
                
                if h == '-' or h1 == '-' or h2 =='-':
                    print("Не нормируемые значнеия h, h1, h2 для исп. EF, при заданных DN и PN")
                    return "Не нормируемые значнеия h, h1, h2 для исп. EF, при заданных DN и PN"
                
                h2 = float(h2)
                h1 = float(h1)
                h = float(h) 
                
                L = b + b1 + (h1 - h2) - h + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
            
            elif  execution == 'B':
                L = b + b1 + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
            
            else: 
                gasket = int(S)       
                L = b + b1 + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
                
            L = L + tolerance
            return {'length':L, 'num_studs': int(num_studs), 'gasket': gasket}

        # Условие на Межфалнец
        case 2:
            num_studs = int(dimensions.iloc[0, col_idx])/2
            build_length = int(build_length)
            
            if execution == 'EF':
                h2 = float(surface_dimension.loc[0,'h2'])
                h1 = float(surface_dimension.loc[0,'h1'])
                h = float(surface_dimension.loc[0,'h'])
                L = build_length + (b + (h1 - h2) - h + bolt_diameter + step*3 + b1_obturator)*2 + tolerance
            
            elif  execution == 'B':
                L = build_length + (b + bolt_diameter + gasket + step*3 + b1_obturator)*2 + tolerance
            
            else:
                gasket = int(S)      
                L = build_length + (b + bolt_diameter + gasket + step*3 + b1_obturator)*2 + tolerance
             
            return {'length':L, 'num_studs': int(num_studs), 'gasket': gasket}

################################################################################################################
# Функции для ASME
################################################################################################################
# Конвертер PN в pressure_class
def pn_press_class(PN):
    path = get_resource_path(r'ASME1610\Класс давления к PN.csv')
    pressor_class = open_file_pd(path) 
    for el in range(len(list(pressor_class['PN']))):
        if int(pressor_class.loc[el, 'PN']) >= int(PN.replace('PN','')):
            press_class = pressor_class.loc[pressor_class['PN'] == list(pressor_class['PN'])[el], 'press_class'].reset_index(drop=True)
            press_class.index[0]
            return press_class
        else:   
            continue
    print(f"заданному {PN} не найден соответсвующий класс даваления из ASME")
    return None

# Конвертер DN в дюймы    
def dn_inch(DN):
    path = get_resource_path(r'ASME1610\дюймы к DN.csv')
    inches = open_file_pd(path)
    for idx in range(len(inches)):
        dn = inches.loc[idx,'DN']
        if dn == (DN.replace('DN','')):
            DN = inches.loc[inches['DN'] == list(inches['DN'])[idx], 'Inches'].reset_index(drop=True)
            DN.index[0]
            return DN
        else:   
            continue
    print(f"заданному {DN} не найден соответсвующий DN из ASME")
    return None

# Ф-я для получения данных для конкретного фланца по DN PN
def get_asme_data_flange(all_data, DN, PN):
    pres_class = int(pn_press_class(PN))
    diametr = int(dn_inch(DN.replace('DN', '')))
    data = all_data[
            (all_data['Pressure_class'] == pres_class) &
            (all_data['DN'].astype(str) == str(diametr))]
    return data    

# Ф-я для определения шпильки
def stud_asme(path, deimensions):
    all_data = open_file_pd(path)
    data = all_data[
        (all_data['Pressure_class'] == deimensions.loc[0, 'Pressure_class']) &
        (all_data['DN'] == deimensions.loc[0, 'DN'])].reset_index(drop=True).reset_index(drop=True)
    data.index[0]
    return data

#Ф-я для определения запаса на толщину прокладки
def get_s_size(PN, DN):
    press_class = int(pn_press_class(PN)[0])
    all_data_s = (open_file_pd(size_s))
    data_s = all_data_s[(all_data_s['DN'] == DN.replace('DN', '')) & 
                       (all_data_s['Pressure_class'].astype(int) == press_class)].reset_index(drop=True)
    
    logger.debug(f"\ndata_s content: {data_s}")
    
    if data_s.empty or pd.isna(data_s.loc[0,'S']):
        messagebox.showerror("Ненормируемая прокладка для \"J\" или \"RTJ\"","По введённым данным DN: {DN}, PN: {PN} \n  отсутсвует нормируемая ASMEb1610 толщина толщина прокладки S \n ПРОВЕРЬТЕ ВВЕДЁННЫЕ ДАННЫЕ!")
        return None
    
    data_s.index[0]
    
    S = (data_s.loc[0, 'S'].split('('))[0]
    return float(S)

# Ф-я получения данных по типам фланца и исполнения
def ASME_get_flange_dimensions(DN, PN, flange_type):
    
    pres_class = pn_press_class(PN)
    if pres_class is None:
        return None
    pres_class = pres_class.loc[0]
    
    if flange_type == "1":
        path = get_resource_path(r'ASME1610\Плоский фалнец(ASME).csv')
        all_data = open_file_pd(path)
        data = load_string_data(all_data, DN, Pres_class=pres_class)
        return data
    elif flange_type == "2":
        path = get_resource_path(r'ASME1610\Приварной фланец.csv')
        all_data = open_file_pd(path)
        data = load_string_data(all_data, DN, Pres_class=pres_class)
        return data
    else: 
        print(f"Указан несуществующий тип фланца: {flange_type}")

# функция расчёта длины для ASME до класса 400
def asme_lenght_b400(C, nut_height, step, execution, PN, DN, gasket, obturator_thickness):
    
    # Допуск на толщины фланцев
    tolerance = get_tolerance(C)
        
    # Толщина прокладки
    if execution == 'J' or execution == 'RTJ':
        S = get_s_size(PN, DN.replace('DN', ''))
        if S == None:
            return 
    else: S = 0  
        
    if obturator_thickness != 0 and obturator_thickness is not None:
        S = S * 2
        gasket = gasket * 2
    else:
        obturator_thickness = 0    
        
    if  execution == 'RF':
        L = C * 2 + tolerance + (2 * nut_height) + (step * 3 * 2) + gasket  + obturator_thickness
        return {'length': L, 'gasket': gasket}
    
    elif execution == 'RTJ':
        gasket = S
        L = C * 2 + tolerance + (2 * nut_height) + step * 3 * 2 + gasket + obturator_thickness
        return {'length': L, 'gasket': gasket}

# функция расчёта длины для ASME после класса 400
def asme_lenght_a400(C, rf, nut_height, step, execution, PN, DN, gasket, obturator_thickness):
    
    # Допуск на толщины фланцев
    tolerance = get_tolerance(C)
     
    # Толщина прокладки
    if execution == 'J' or execution == 'RTJ':
        S = get_s_size(PN, DN.replace('DN', ''))
        if S == None:
            return 
    else: S = 0  
        
    if obturator_thickness != 0 and obturator_thickness is not None:
        S = S * 2 
        gasket = gasket * 2
    else:
        obturator_thickness = 0
        
    if  execution == 'RF':
        L = (C+rf) * 2 + tolerance + (2 * nut_height) + (step * 3 * 2) + gasket + obturator_thickness
        return {'length': L, 'gasket': gasket}
    
    elif execution == 'RTJ':
        gasket = S
        L = (C+rf) * 2 + tolerance + (2 * nut_height) + step * 3 * 2 + gasket + obturator_thickness
        return {'length': L, 'gasket': gasket}

def asme_stud_length_counting(dimensions, DN, PN, flange_type, execution, interflange_connection, obturator_thickness, build_lenght, gasket):
    if not dimensions.empty:
            if pd.notna(dimensions.at[0, 'C']):

                stud = stud_asme(asme_studs, dimensions)
                C = (dimensions.at[0, 'C'])
                C = float(C.replace(',', '.'))

                # Димаетр резьбы
                bolt_diameter = (stud.loc[0, 'Diam'])
                N = int(stud.loc[0, 'N'])
                numb_nut = int(stud.loc[0, 'N']) * 2

                if execution == '1':
                    tablet_lenght = (stud.loc[0, 'L_RF'])
                elif execution == '2':
                    tablet_lenght = (stud.loc[0, 'L_RTJ'])       
    
                thread_pitch_data = open_file_pd(path_thread_pitch)   
                pitch = thread_pitch_data[thread_pitch_data['Diam'] == bolt_diameter.replace('M', 'М')].reset_index(drop=True)
                pitch.index[0]

                step = float(pitch.loc[0, 'P'].replace(',', '.'))
                nut_height = int(bolt_diameter.replace('M', ''))             

                # Расчет длины шпильки
                rf = float(dimensions.loc[0, 'RF'].replace(',', '.'))
                match interflange_connection:

                    # Фланцевое соединение
                    case '1':
                        #Условие на класс
                        if int(dimensions.loc[0, 'Pressure_class']) < 400:
                            report_data = asme_lenght_b400(C, nut_height, step, execution, PN, DN, gasket, obturator_thickness)
                            report_data.update({'flange_type': 'Slip-on' if flange_type == '1' else 'Welding neck' ,'num_studs': N, 'step': step, 'bolt_diameter': bolt_diameter})
                            
                            return report_data
                            
                        else:
                            report_data = asme_lenght_a400(C, rf, nut_height, step, execution, PN, DN, gasket, obturator_thickness)
                            report_data.update({'flange_type':'Slip-on' if flange_type == '1' else 'Welding neck' ,'num_studs': N, 'step': step, 'bolt_diameter': bolt_diameter})
                            
                            return report_data
    
                    # Межфланцевое соединение
                    case '2':
                        #кол-во шпилек
                        
                        build_lenght = float(build_lenght)
                        
                        # Массив для отчета    
                        report_data = {}
                        
                        tolerance = get_tolerance(C)
                        # Получение строительной длины
                        
                        if int(dimensions.loc[0, 'Pressure_class']) < 400:
                            L = build_lenght + (C + nut_height + gasket + step*3) * 2 + tolerance
                            
                        else:
                            L = build_lenght + (C + rf + nut_height + gasket + step*3) * 2 + tolerance
                report_data.update({'flange_type':'Slip-on' if flange_type == '1' else 'Welding neck', 'length': L, 'num_studs': N, 'step': step, 'bolt_diameter': bolt_diameter, 'gasket': gasket})
                return report_data