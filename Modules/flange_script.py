import os
import sys
import signal
import pandas as pd
import numpy as np


def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def open_file_pd(path):
    df = pd.read_csv(path, sep=';',dtype=str ,header=0, engine='python')
    return df

# Ф-я окргуления длины шпильки
def stud_round(L):
    # Правило округления для шпилек       
    L = round(L,2)
    if L % 10 <= 3:
        L = (L // 10) * 10 
    elif L % 10 > 3:
        delta = (10 - (L % 10)) / 10
        L = round(L / 10 + delta) * 10
    return L

# Ф-я для объединеня таблиц с созданием ползаголовков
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
        data = all_data[(all_data['DN'] == DN[0]) 
                        & (all_data['Pressure_class'] == Pres_class)].reset_index(drop=True)

    return data        

# Ф-я для определения допусков
def get_tolerance(flange_thikness):
        # Размер на допуск
    if flange_thikness < 19:
        return 2
    elif flange_thikness >= 19 and flange_thikness < 50:
        return 3
    else:
        return 4

################################################################################################################################ 
#Загрузка данных под ГОСТ
################################################################################################################################      

# Ф-я загрузки данных фланцев по типам
def load_flange_data(DN, PN, type_flange):
    if type_flange == '1':
        data_01 = load_string_data(type_01_data, DN, PN,)
        return data_01
    elif type_flange == '11':
        data_11 = load_string_data(type_11_data, DN, PN,)
        return data_11
    else:
        input("Указанный тип фланца отсутсвует, нажмите любую клавишу для продолжения")
        main()
        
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
def get_gasket_thikness(DN):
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
        
# Ф-я для определения толщины обтюратора
def get_obturator_thickness(DN, PN, is_obturator, execution, df_list):
    if int(is_obturator) == 1:
        headers = ['B', 'EF', 'J']
        
        merged_table = get_merged_table(df_list, headers)
        
        if execution in headers[1]:
            execution = headers[1]
            execut_table =  merged_table.xs(execution, level=0, axis=1)
            
            obturator = execut_table[(execut_table[('PN')] == PN.replace('PN', '')) 
                                    & (execut_table[('DN')] == DN.replace('DN', ''))]

            if obturator.empty:
                obturator = int(input("Не удалось найти нормируемый по АТК26-18-5-93 обтюратор.\nВведите толщину своего обтюратора: "))
                
                return obturator
            else:
                obturator = obturator.rename(index={obturator.index[0]: 0})
                b1_thickness, h1, h2  = int(obturator.loc[0,'b']),int(obturator.loc[0, 'h1']), int(obturator.loc[0, 'h2'])
                
                return b1_thickness + h2 - h1  
        else:
            execut_table =  merged_table.xs(execution, level=0, axis=1)
            data_string = execut_table[(execut_table[('PN')] == PN.replace('PN', '')) 
                                        & (execut_table[('DN')] == DN.replace('DN', ''))].reset_index(drop=True)
            
            if data_string.empty:
                obturator = int(input("Не удалось найти нормируемый по АТК26-18-5-93 обтюратор.\nВведите толщину своего обтюратора: "))
                
                return obturator
            else:
                data_string.index = [0]
                
            # Значение длины обтюратора
            obturator = data_string.loc[0, 'b']
            
            if pd.isna(obturator) or obturator == None :
                obturator = int(input("Не удалось найти нормируемый по АТК26-18-5-93 обтюратор.\nВведите толщину своего обтюратора: "))
                
                return obturator           
            else:  
                
                return int(obturator) 
             
# Ф-я для нахождения строительной длины для PN до 16 по рядам
def until_PN16(idx, heads_list, DN):
    row = int(input("Для PN до 16Бар необходимо выбрать ряд согласно таблице 4 ГОСТ28908-91.\nВведите номер ряда: ")) - 1 
    try:
        lenght = int(build_lenghts_data.loc[build_lenghts_data['DN'] == DN.replace('DN',''), heads_list[row]].values[0])
        confirmation = int(input(f"Согласно ГОСТ28908-91 по заданным данным найдена строительная длина:\nL = {lenght}.\nподтверждаете указанную длину? (да - 1, нет - 2): "))
        
        if  confirmation == 1:
            return lenght
        elif confirmation == 2:
            lenght = int(input("Введите строительную длину: "))
            return lenght
        else:
            print("Введен неккоректный ответ! Попробуйте ещё раз")
            until_PN16    
    except:
        lenght = int(input(f"в ГОСТ28908-91 в таблице 4 по {row} ряду отсутствует строительбная длина {DN}, введите собственную строительную длину:\nL = "))
        return lenght
        
# Ф-я для нахождения строительной длины для PN более 16
def after_PN16(idx, heads_list, DN):
    try:
        lenght = int(build_lenghts_data.loc[build_lenghts_data['DN'] == DN.replace('DN', ''), heads_list[idx]].values[0]) 
        confirmation = int(input(f"Согласно ГОСТ28908-91 по заданным данным найдена строительная длина:\nL = {lenght}.\nподтверждаете указанную длину? (да - 1, нет - 2): "))
    
        if  confirmation == 1:
            return lenght
        
        elif confirmation == 2:
            lenght = int(input("Введите строительную длину: "))
            return lenght
        
        else:
            print("Введен неккоректный ответ! Попробуйте ещё раз")
            after_PN16 
    except IndexError as IEr:
        lenght = int(input(f"в ГОСТ28908-91 в таблице 4 отсутствует строительбная длина {DN}, введите собственную строительную длину:\nL = "))
        return lenght
        
# Ф-я для получения строит. длины из таблицы 4 ГОСТ28908-91
def get_build_lenght(DN, PN ,interflange_connection):
    # Желает пользователь сам ввести знчение сторительной длины или взять по ГОСТУ 
    answer = input("Задать строительную длину - 1; Определение строительой длины по ГОСТУ - 2\n").strip().upper()
    if answer.lower() == 'q':
        return 
     
    elif answer == '1':
            lenght = int(input("Введите строительную длину: "))
            return lenght  
        
    elif answer ==  '2':    
        if interflange_connection == '2':
            heads = build_lenghts_data.columns.to_list()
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
                    build_lenght = until_PN16(idx, heads, DN)
                    return build_lenght
                case _:
                    build_lenght = after_PN16(idx, heads, DN)
                    return build_lenght
    
    else: 
        print("Введён некорректный ответ! Попробуйте ещё раз.\n")
        get_build_lenght(DN, PN ,interflange_connection, answer)
        
# Ф-я для расчёта длины шпильки
def stud_lenght(dimensions, surface_dimension, 
                main_flange_dimensions, bolt_diameter, step, gasket, execution, 
                DN, PN, interflange_connection, build_lenght, b1_obturator=None):
 
        # Толщина овальной прокладки
    S = get_s_size(PN, DN.replace('DN', ''))
    
    if build_lenght == 0:    
        # Проверка ряда для основного фланца
        if pd.notna(main_flange_dimensions.loc[0, 'b1']):
            b1 = float(main_flange_dimensions.loc[0, 'b1'])
        elif pd.notna(main_flange_dimensions.loc[0].get('b1.1')):
            b1 = float(main_flange_dimensions.loc[0].get('b1.1'))
        else:
            print("Отсутствует значение для толщины ОСНОВНОГО фланца по ГОСТ33259!")
            b1 = float(input("Введите значение толщины основного фланца\n(или 'q', для выхода.) "))  
    
    # Проверка ряда для ответного фланца
    if pd.notna(dimensions.loc[0, 'b']):
        b = float(dimensions.loc[0, 'b'])
    elif pd.notna( dimensions.loc[0].get('b1,1')):
        b = float(dimensions.loc[0].get('b1,1'))
    else:
        print("Отсутствует значение для толщины ОТВЕТНОГО фланца по ГОСТ33259!")
        b = float(input("Введите значение толщины ответного фланца\n(или 'q', для выхода.) "))       
    
    # Размер на допуск
    tolerance = get_tolerance(b)
   
    # Проверка наличия значения обтюратора
    if b1_obturator is None:
        b1_obturator = 0
    else:
        S = S * 2
        gasket = gasket * 2
    
    col_idx = dimensions.columns.get_loc('n')
    
    # Условие на Фалнец
    match int(interflange_connection):
        case 1:
            if execution == 'F' or execution == 'E':
                h2 = float(surface_dimension.loc[0,'h2'])
                h1 = float(surface_dimension.loc[0,'h1'])
                h = float(surface_dimension.loc[0,'h'])
                
                L = b + b1 + (h1 - h2) - h + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
            
            elif  execution == 'B':
                L = b + b1 + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
            
            else: 
                gasket = int(S)       
                L = b + b1 + (2 * bolt_diameter) + (step * 3 * 2) + gasket + b1_obturator
                
            L = L + tolerance
            return L, col_idx, gasket

        # Условие на Межфалнец
        case 2:
            if execution == 'F' or execution == 'E':
                h2 = float(surface_dimension.loc[0,'h2'])
                h1 = float(surface_dimension.loc[0,'h1'])
                h = float(surface_dimension.loc[0,'h'])
                L = build_lenght + (b + (h1 - h2) - h + bolt_diameter + step*3 + b1_obturator)*2 + tolerance
            
            elif  execution == 'B':
                L = build_lenght + (b + bolt_diameter + gasket + step*3 + b1_obturator)*2 + tolerance
            
            else:
                gasket = int(S)      
                L = build_lenght + (b + bolt_diameter + gasket + step*3 + b1_obturator)*2 + tolerance
             
            return L, col_idx, gasket

# Загрузка данных по ГОСТу
# Загрузка путей
surface_flange_csv = get_resource_path("ГОСТ33259\размеры уплотн поверх фланцев.csv")
type_01_csv = get_resource_path("ГОСТ33259\тип 01(UTF-8).csv")
type_11_csv = get_resource_path("ГОСТ33259\тип 11(UTF-8).csv")
b1_csv = get_resource_path("ГОСТ33259\тип 21 (b)стальных литых корпуса арматуры.csv")
studs = get_resource_path("ГОСТ33259\Шаг резьб(UTF-8).csv")
build_lenght = get_resource_path("ГОСТ33259\Строительные длины.csv")
obturator_B = get_resource_path("ГОСТ33259\Обтюратор(B).csv")
obturator_EF = get_resource_path("ГОСТ33259\Обтюратор(EF).csv")
obturator_J = get_resource_path("ГОСТ33259\Обтюратор(J).csv")

# Загрузка данных из таблиц
surface_flange_data = open_file_pd(surface_flange_csv)
type_11_data = open_file_pd(type_11_csv)
type_01_data = open_file_pd(type_01_csv)
b1_data = open_file_pd(b1_csv)
studs_data = open_file_pd(studs)
build_lenghts_data = open_file_pd(build_lenght)

# Сипсок таблиц по исполнениям для толщин обтюратора
obturator_B_data = open_file_pd(obturator_B)
obturator_EF_data = open_file_pd(obturator_EF)
obturator_J_data = open_file_pd(obturator_J)
obtur_data = [obturator_B_data, obturator_EF_data, obturator_J_data]


# Функция под ГОСТ
def GOST33259():
    # Тип межфлацевого соединения
    interflange_connection = input("Выберите тип соединения фланцев: 1 - фланцевое; 2 - Межфланцевое. ").strip().upper()
    if interflange_connection.lower() == 'q':
        return   
    
    # Наличие обтрютартора
    is_obturator = int(input("Наличие обтюратора: да - 1, нет - 2 "))
    if interflange_connection.lower() == 'q':
        return
    
    DN_input = input("Введите DN (число) или 'q' для выхода: ").strip()
    if DN_input.lower() == 'q':
        return
    DN = f"DN{DN_input}"
    PN = f"PN{input('Введите PN (число): ').strip()}"
    
    # Нахождение стороительной длины
    if interflange_connection == '2':
        build_lenght = get_build_lenght(DN, PN ,interflange_connection)
    elif interflange_connection == '1':
        build_lenght = 0
          
    flange_type = input("Введите тип фланца (1 (до 25PN), 11): ").strip()
    if flange_type == '1' and int(PN.replace('PN','')) > 25:
        input(F"Тип фланца {flange_type} рассчитан до PN25.\n\nнажмите клавишу, любую для продолжения.")
        main()
        
    execution = input("Введите исполнение фланца (B, E, F, J): ").strip().upper()   
    if interflange_connection.lower() == 'q':
        return
    
    obturator_thickness = get_obturator_thickness(DN, PN, is_obturator, execution, obtur_data)

    # ВЫбор прокладки если исполнение не J
    if execution != 'J':
        gasket_type = input("Выберите тип прокладки: ПОН-1, СНП-2: ").strip().upper()
        if interflange_connection.lower() == 'q':
            return
        if gasket_type == '1':
            gasket = 3
        elif gasket_type == '2':
            gasket = get_gasket_thikness(DN)
    else:     
        gasket = 0
    
    surface_dimension = load_string_data(surface_flange_data, DN, PN)
    dimensions = load_flange_data(DN, PN, flange_type) 
    main_flange_dimensions = load_string_data(b1_data, DN, PN)
    
    if not dimensions.empty:
        print(f"\nРазмеры фланца {DN} {PN} тип {flange_type} исполнение {execution}:\n{dimensions}")
               
        thread = (dimensions.loc[0, 'Номинальный диаметр болтов или шпилек'] 
                if dimensions.loc[0, 'Номинальный диаметр болтов или шпилек'] != '-' 
                or not dimensions.loc[0, 'Номинальный диаметр болтов или шпилек']  
                else dimensions.loc[0, 'Номинальный диаметр болтов или шпилек,1']
                )  
    
        thread = thread.replace('M','М')
        thread_diam = studs_data[studs_data['Diam'] == str(thread)].reset_index(drop=True)
        thread_diam.index = [0]
        
        step = (thread_diam.loc[0, 'P'])
        step = float(step.replace(',', '.'))  
            
        bolt_diameter = int(thread.replace('М', ''))  
        
        # Расчёт длины шпильки
        try: 
            L, col_idx, gasket = stud_lenght(dimensions, surface_dimension, main_flange_dimensions, bolt_diameter,
                                    step, gasket, execution, DN, PN, interflange_connection, build_lenght, b1_obturator=obturator_thickness)
            try: 
                #Если фланец количесвто отврестий отсатется таким же, иначе /2
                if interflange_connection == '1':
                    n = int(dimensions.iloc[0, col_idx])
                else:
                    n = int(dimensions.iloc[0, col_idx])/2
            except:
                col_idx = col_idx+1  
                if interflange_connection == '1':
                    n = int(dimensions.iloc[0, col_idx])
                else:
                    n = int(dimensions.iloc[0, col_idx])/2
                    
            if is_obturator == 1:
                #вывод данных о шпилке без обтюратора
                print(f"\nШпилька без обтюратора:\nдлина - {stud_round(L-obturator_thickness-gasket/2)}")    
                print(f"Количество : {n}")
                print(f"Количество гаек: {n*2}")
                print(f"Номинальный диаметр резьбы: М{bolt_diameter}")
                
                #вывод данных о шпилке с обтюратором
                print(f"\nШпилька с обтюратором:\nдлина - {stud_round(L)}")    
                print(f"Количество : {n}")
                print(f"Количество гаек: {n*2}")
                print(f"Номинальный диаметр резьбы: М{bolt_diameter}")
                
            else:         
                print(f"\nДлина шпильки: {stud_round(L)}")    
                print(f"Общее количество шпилек: {n*2}")
                print(f"Общее количество гаек: {n*4}")
                print(f"Номинальный диаметр резьбы: М{bolt_diameter}")
                
        except ValueError as ve:
            print(f"\nДанные неверного типа: {str(ve)}")

    else:
        print("\nДанные не найдены для указанных параметров!")
    print("\n" + "="*50 + "\n")

################################################################################################################################
# Загрузка данных по ASME
################################################################################################################################   

# Загрузка данных по путям 
type_RF_csv = get_resource_path("ASME1610\Плоский фалнец(ASME).csv") #Плоский фланец
type_WELD_csv = get_resource_path("ASME1610\Приварной фланец.csv") #Приварной фланец
S_size = get_resource_path("ASME1610/ТаблицаS.csv") #S для RTJ
rtj_facings = get_resource_path("\ASME1610\Размеры канавок.csv") #поверхность для RTJ
asme_studs = get_resource_path("ASME1610\Длины шпилек по ASME(UTF-8).csv") #Шпильки по ASME16.5
path_thread_pitch = get_resource_path("ГОСТ33259\Шаг резьб(UTF-8).csv") #Шаги для резьб
size_s = get_resource_path("ASME1610\ТаблицаS.csv") #Запас на прокладку - S
stud = get_resource_path("ASME1610\Длины шпилек по ASME(UTF-8).csv")
asme_build_lenght = get_resource_path("ASME1610\Строительные длины по ASME.csv") #Стротельные длины по ASME

# Конвертер PN в pressure_class
def pn_press_class(PN):
    pressor_class = open_file_pd('ASME1610\Класс давления к PN.csv')
    for el in range(len(list(pressor_class['PN']))):
        if int(pressor_class.loc[el, 'PN']) >= int(PN.replace('PN','')):
            press_class = pressor_class.loc[pressor_class['PN'] == list(pressor_class['PN'])[el], 'press_class'].reset_index(drop=True)
            press_class.index[0]
            return press_class
        else:   
            continue
    print(f"заданному {PN} не найден соответсвующий класс даваления из ASME")

# Конвертер DN в дюймы    
def dn_inch(DN):
    inches = open_file_pd('ASME1610\дюймы к DN.csv')
    for idx in range(len(inches)):
        dn = inches.loc[idx,'DN']
        if dn == (DN.replace('DN','')):
            DN = inches.loc[inches['DN'] == list(inches['DN'])[idx], 'Inches'].reset_index(drop=True)
            DN.index[0]
            return DN
        else:   
            continue
    print(f"заданному {DN} не найден соответсвующий DN из ASME")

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

# Ф-я для определения толщины обтюратора
def get_obturator_thickness_ASME(DN, PN, is_obturator, execution, df_list):
    
    if execution == '1':
        execution = 'B'
        thikness = get_obturator_thickness(DN, PN, is_obturator, execution, df_list)
        return thikness
    
    elif execution == '2':
        execution = 'J'
        thikness = get_obturator_thickness(DN, PN, is_obturator, execution, df_list)
        return thikness
    
    else:
        print("Введен неверный тип исполнения! Повторите ввод.")
        execution = input("Введите исполнение фланца (1 - RF, 2 - RTJ): ").strip().upper()
        get_obturator_thickness_ASME(DN, PN, is_obturator, execution, obtur_data)

#Ф-я для определения запаса на толщину прокладки
def get_s_size(PN, DN):
    press_class = int(pn_press_class(PN)[0])
    all_data_s = (open_file_pd(size_s))
    data_s = all_data_s[(all_data_s['DN'].astype(int) == int(DN.replace('DN', ''))) & 
                       (all_data_s['Pressure_class'].astype(int) == press_class)].reset_index(drop=True)
    data_s.index[0]
    S = float(data_s.loc[0, 'S'].split('(')[0])
    return S

# Ф-я получения данных по типам фланца и исполнения
def ASME_get_flange_dimensions(DN, PN, flange_type):
    pres_class = pn_press_class(PN)
    pres_class = pres_class.loc[0]
    if flange_type == "1":
        all_data = open_file_pd('ASME1610\Плоский фалнец(ASME).csv')
        data = load_string_data(all_data, DN, Pres_class=pres_class)
        return data
    elif flange_type == "2":
        all_data = open_file_pd('ASME1610\Приварной фланец.csv')
        data = load_string_data(all_data, DN, Pres_class=pres_class)
        return data
    else: 
        print(f"Указан несуществующий тип фланца: {flange_type}")

# функция расчёта длины для ASME до класса 400
def asme_lenght_b400(C, nut_hight, step, execution, PN, DN, gasket, obturator_thickness):
    
    # Допуск на толщины фланцев
    tolerance = get_tolerance(C)
        
    S = get_s_size(PN, DN) 
        
    if obturator_thickness != 0 and obturator_thickness is not None:
        S = S * 2
        gasket = gasket * 2
    else:
        obturator_thickness = 0    
        
    if  execution == '1':
        L = C * 2 + tolerance + (2 * nut_hight) + (step * 3 * 2) + gasket  + obturator_thickness
    elif execution == '2':
        gasket = get_s_size(PN, DN) 
        L = C * 2 + tolerance + (2 * nut_hight) + step * 3 * 2 + gasket + obturator_thickness
    
    return L, gasket

# функция расчёта длины для ASME после класса 400
def asme_lenght_a400(C, rf, nut_hight, step, execution, PN, DN, gasket, obturator_thickness):
    
    # Допуск на толщины фланцев
    tolerance = get_tolerance(C)
    
    S = get_s_size(PN, DN)
        
    if obturator_thickness != 0 and obturator_thickness is not None:
        S = S * 2 
        gasket = gasket * 2
    else:
        obturator_thickness = 0
        
    if  execution == '1':
        L = (C+rf) * 2 + tolerance + (2 * nut_hight) + (step * 3 * 2) + gasket + obturator_thickness
    elif execution == '2':
        gasket = get_s_size(PN, DN) 
        L = (C+rf) * 2 + tolerance + (2 * nut_hight) + step * 3 * 2 + gasket + obturator_thickness
    return L, gasket

# Стороительная длина по ASME (пока не является необходимой)
def get_build_lenght_asme(DN, PN, interflange_connection):
    match interflange_connection:
        case '2':
            all_data = open_file_pd(asme_build_lenght)
            
            Pressure_class = pn_press_class(PN)[0]
            data_string = all_data[(all_data['DN'].astype('string').str.split(n=1).str[0] == DN.replace('DN', '')) 
                            & (all_data['Pressure_class'].astype('int') == int(Pressure_class))].reset_index(drop=True)
            data_string.index = [0]
            
            if data_string.loc[0,'A'] == None:
                lenght = int((data_string.loc[0, 'B']).split('(')[0])
                return lenght
            else:
                lenght = int((data_string.loc[0,'A']).split('(')[0])
                return lenght
        case '1':
            return None
        case _:
            print("Введен неверный ответ для типа соедеиненя. Повторите попытку:\nВыберите тип соединения фланцев: 1 - фланцевое; 2 - Межфланцевое ")
            get_build_lenght_asme(DN, PN, interflange_connection)
            
# Функция под ASME
def ASME1605():

    # Тип межфлацевого соединения
    interflange_connection = input("Выберите тип соединения фланцев: 1 - фланцевое; 2 - Межфланцевое ").strip().upper()
    if interflange_connection.lower() == 'q':
        return        
    
    # Наличие обтрютартора
    is_obturator = input("Наличие обтюратора: да - 1, нет - 2 ")
    if is_obturator.lower() == 'q':
        return

    DN_input = input("Введите DN (число) или 'q' для выхода: ").strip()
    if DN_input.lower() == 'q':
        return
    DN = f"DN{DN_input}"
    PN = f"PN{input('Введите PN (число): ').strip()}"

    flange_type = input("Введите тип фланца (1 - Slip-On(плоский), 2 - Weldding-Neck(приварной)): ").strip()
    execution = input("Введите исполнение фланца (1 - RF, 2 - RTJ): ").strip().upper()

    # Определение толщины обтюратора
    obturator_thickness = get_obturator_thickness_ASME(DN, PN, is_obturator, execution, obtur_data)

    # определение размера прокладки, если тип исполнения не RTJ
    if execution != '2':
        gasket_type = input("Выберите тип прокладки: ПОН-1, СНП-2: ").strip().upper()
        if gasket_type == '1':
            gasket = 3
        elif gasket_type == '2':
            gasket = get_gasket_thikness(DN)
    else:     
        gasket = 0

    dimensions = ASME_get_flange_dimensions(DN, PN, flange_type) 

    if not dimensions.empty:
        print(f"\nРазмеры фланца {DN} {PN} тип {flange_type} исполнение {execution}:")
        print(dimensions)

        if pd.notna(dimensions.at[0, 'C']):

            stud = stud_asme(asme_studs, dimensions)
            C = (dimensions.at[0, 'C'])
            C = float(C.replace(',', '.'))

            # Димаетр резьбы
            bolt_diameter = (stud.loc[0, 'Diam'])
            N = int(stud.loc[0, 'N']) * 2
            numb_nut = int(stud.loc[0, 'N']) * 4

            if execution == '1':
                tablet_lenght = (stud.loc[0, 'L_RF'])
            elif execution == '2':
                tablet_lenght = (stud.loc[0, 'L_RTJ'])       
  
            thread_pitch_data = open_file_pd(path_thread_pitch)   
            pitch = thread_pitch_data[thread_pitch_data['Diam'] == bolt_diameter.replace('M', "М")].reset_index(drop=True)
            pitch.index[0]

            step = float(pitch.loc[0, 'P'].replace(',', '.'))
            nut_hight = int(bolt_diameter.replace('M', ''))             

            # Расчет длины шпильки
            try:
                rf = float(dimensions.loc[0, 'RF'].replace(',', '.'))
                match int(interflange_connection):

                    # Фланцевое соединение
                    case 1:
                        #Условие на класс
                        if int(dimensions.loc[0, 'Pressure_class']) < 400:
                            L, gasket = asme_lenght_b400(C, nut_hight, step, execution, PN, DN, gasket, obturator_thickness)
                            
                        else:
                            L, gasket = asme_lenght_a400(C, rf, nut_hight, step, execution, PN, DN, gasket, obturator_thickness)
     
                    # Межфланцевое соединение
                    case 2:
                        #кол-во шпилек
                        N = N/2
            
                        tolerance = get_tolerance(C)
                        # Получение строительной длины
                        build_lenght = get_build_lenght(DN, PN ,interflange_connection)
                        
                        if int(dimensions.loc[0, 'Pressure_class']) < 400:
                            L, gasket = build_lenght + (C + nut_hight + gasket + step*3) * 2 + tolerance
                            
                        else:
                            L, gasket = build_lenght + (C + rf + nut_hight + gasket + step*3) * 2 + tolerance
         
                if is_obturator == '1':
                #вывод данных о шпилке без обтюратора
                    print(f"\nШпилька без обтюратора:\nдлина - {stud_round(L-obturator_thickness-gasket/2)}")    
                    print(f"Количество : {N}")
                    print(f"Количество гаек: {N*2}")
                    print(f"Номинальный диаметр резьбы: М{bolt_diameter}")
                    
                    #вывод данных о шпилке с обтюратором
                    print(f"\nШпилька с обтюратором:\nдлина - {stud_round(L)}")    
                    print(f"Количество : {N}")
                    print(f"Количество гаек: {N*2}")
                    print(f"Номинальный диаметр резьбы: М{bolt_diameter}")
                else:
                    print(f"\nДлины шпильки:\nРасчетная: {L}\nРекомендуемая по ASME16.5: {tablet_lenght}")
                    print(f"Общее количество шпилек: {N}")
                    print(f"Общее количество гаек: {N * 2}")
                    print(f"Номинальный диаметр резьбы: {bolt_diameter}")
            except ValueError as ve:
                print(f"\nДанные неверного типа: {str(ve)}")
    else:
        print("\nДанные не найдены для указанных параметров!")
    print("\n" + "="*50 + "\n")

def signal_handler(sig, frame):
    print("\nПрограмма завершена.")
    sys.exit(0)

def main():
    signal.signal(signal.SIGINT, signal_handler)
    print("Для выхода нажмите Ctrl+C или закройте окно.\n")
    
    while True:
        try:
            # Тип стандата
            StandartType = input("Выберите стандарт: 1 - ГОСТ-33259; 2 - ASME-16.05. 'q' для выхода:\n").strip()
            if StandartType.lower() == 'q':
                break
            elif StandartType =='1':
                GOST33259()
                
            elif StandartType == '2':
                ASME1605()
                
        except Exception as e:
            error_type = type(e).__name__
            print(f"\nОшибка типа {error_type}: {str(e)}\nПопробуйте снова.\n")

if __name__ == "__main__":
    main()