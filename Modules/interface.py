import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageOps
from tksheet import Sheet
import pyperclip
import pandas as pd
import os, tempfile, logging

from root import root, main_bg, style, icon
from root import unique_entry_style, unique_combobox_style, unique_label_style, unique_radiobutton_style, unique_button_style
from subinterface import counting, execel_report
from backend import smooth, get_resource_path
from table import show_df_tree


# логгирование
# файл лога в системной временной папке 
logger = logging.getLogger("logger")

logger.setLevel(logging.DEBUG)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.DEBUG) 

formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

console_handler.setFormatter(formatter)

logger.addHandler(console_handler)

################################################################################################################
#ОСНОВНОЕ МЕНЮ
################################################################################################################
def main():
    #глобальные переменные
    global container, bd, pad_butt_to_Label, is_text, table_list
    table_list = []
    
    # Логотип для главного меню
    path_name = get_resource_path('Картинки\Логотип.png')
    logo_img  = Image.open(path_name).convert("RGBA")
    
    root.iconphoto(False, icon)
    root.title("Калькулятор для расчета шпилек")
    
    # Рамеры окна
    window_width = 900
    window_height = 800
    
    # получаем размеры экрана
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # вычисляем координаты для центрирования
    x = (screen_width // 2) - (window_width // 2)
    y = (screen_height // 2) - (window_height // 2)

    # задаём позицию окна
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    root.grid_columnconfigure(0, weight=4)
    root.grid_columnconfigure(1, weight=4)
    root.grid_columnconfigure(2, weight=1)
    root.grid_columnconfigure(3, weight=2)

    root.grid_rowconfigure(0, weight=1)
    root.grid_rowconfigure(1, weight=1)
    root.grid_rowconfigure(2, weight=1)
    
    bd=1 # толщина сетки
    pad_butt_to_Label = 10

    # Фреймы 
    logo_name_container = tk.Frame(root, bg=main_bg)  # рамка для наглядности
    logo_name_container.grid(row=0, column=1, sticky="s")
    
    container = tk.Frame(root, bd=bd , relief="ridge", bg=main_bg)  # рамка для наглядности
    container.grid(row=1, column=1, sticky="n", padx=0, pady=(35, 10))

    # Шпаргалка по press calss/PN
    unique_label_style("pn_in_class")
    pn_in_class = ttk.Label(root, 
                            text="ANSI | БАР\n125 | 10\n150 | 20\n300 | 50\n400 | 63\n600 | 100\n900 | 150\n1500 | 250\n2500 | 420\n4500 | 720",
                            style="pn_in_class.TLabel")
    pn_in_class.configure(font=("Arial", 10))
    pn_in_class.grid(row=1, column=0, sticky="nw", padx=(60, 0))
    
    # Шпаргалка по Дюймы/DN
    unique_label_style("dn_in_inps")
    pn_in_class = ttk.Label(root, 
                            text="INPS | DN\n1\\2 | 15\n3\\4 | 20\n1 | 25\n1\"1\\4 | 32\n1\"1\\2 | 40\n2 | 50\n2\"1\\2 | 65\n3 | 80\n4 | 100\n5 | 125\n6 | 150\n8 | 200\n10 | 250\n12 | 300\n14 | 350\n16 | 400\n18 | 450\n20 | 500\n24 | 600\n28 | 700\n32 | 800\n36 | 900\n40 | 1000\n48 | 1200\n56 | 1400\n60 | 1500",
                            style="dn_in_inps.TLabel")
    pn_in_class.configure(font=("Arial", 10))
    pn_in_class.grid(row=1, column=3, sticky="ne", padx=(0, 60))

    # Отдельный фрейм под памятку
    jottong_intainer = tk.Frame(root, bg=main_bg)
    jottong_intainer.grid(row=2, column=0, columnspan=4, sticky="n", padx=5, pady=(0, 60))
    
    # Памятка по использованию программы
    unique_label_style("jotting")
    jotting = ttk.Label(jottong_intainer, text="Внимание!!! Использование программы предполагает, что тип присоединения не LUG TYPE!", style="jotting.TLabel")
    style.configure(style="jotting.TLabel", font=("Arial", 12))
    jotting.grid(row=0, column=0)    
    
    # Сглаживание
    logo_img = smooth(logo_img)
    # Умешешние изображения
    logo_img = logo_img.resize((logo_img.width // 4, logo_img.height // 4), Image.LANCZOS)
    tk_img = ImageTk.PhotoImage(logo_img)
    # Размещение изображения
    label_logo_img = ttk.Label(logo_name_container, image=tk_img, background=main_bg)
    label_logo_img.image = tk_img
    label_logo_img.grid(row=0, column=0, sticky="ns")

    #################################################### Переменные ####################################################
    # Переменная для типа соедеинения
    connection_type = tk.StringVar(value="None")
    # Переменная для наличия обтюратора
    is_obtur = tk.StringVar(value="None")
    # Переменная для хранения выбранного значения типа фланца из выпадающего списка
    selected_value = tk.StringVar()   
    # Станатдарт
    standart = tk.StringVar(value="None")
    # Тип фланца
    flange_type = tk.StringVar(value="None")
    # Исполнение фланца
    execution = tk.StringVar(value="None")
    # DN
    DN = tk.StringVar(value=None)
    # PN
    PN = tk.StringVar(value=None)
    # Тип прокладки
    type_gasket = tk.StringVar(value="None")
    # Переменная наличия виджета
    is_text = tk.BooleanVar(value=False)
    
    #################################################### Функции ####################################################
    # Ф-я определения значений для стандарта и типа фланца
    def selceted_flange_type(event=None): 
        choice = selected_value.get()
        if choice == "Тип 01(до PN 25)":
            # Переменная для стандарта (ГОСТ\ASME)
            standart.set("1")
            # Переменная для типа фланца
            flange_type.set("1")
            
        elif choice == "Тип 11":
            standart.set("1")
            flange_type.set("11")
            
        elif choice == "Slip-on":
            standart.set ("2")
            flange_type.set ("1")
            
        elif choice == "Wellding Neck":
            standart.set ("2")
            flange_type.set ("2")
        
        else:
            print("При выборе типа фланца получен несуществующий тип")
            
        execute_list(standart)
        
    #Ф-я для определения выпадающего списка по исполнению фланцев по ГОСТУ\ASME
    def execute_list(standart):
        if standart.get() == "1":
            executuions = ['B', 'EF', 'J']
            print("Стандарт 1")
               
        elif standart.get() == "2":
            executuions = ['RF', 'RTJ']
            print("Стандарт 2")
             
        else:
            print("Получен невреный тип стандарта!!!")
            return  
        
        execution_combo.config(values=executuions, state='readonly')
        execution_combo.current(0)
        
    # Ф-я для прокладки (активно\неактивно)    
    def block_gasket(excecution):
            if excecution == "J" or excecution == "RTJ":
                pon_rb.config(state="disabled"), snp_rb.config(state="disabled")
                type_gasket.set("None")     
            else:
                pon_rb.config(state="normal"), snp_rb.config(state="normal")                  
            
    # Ф-я для проверки введеных DN
    def check_dnpn_value(dn, style_name):
        value = dn.get()
        if value.isdigit() or value == "":
            style.configure(style_name, fieldbackground="Black")  
        else:
            style.configure(style_name, fieldbackground="Red") 
            confirm_button.configure(state="disabled")

    # Ф-я для доступа к кнопке "рассчитать", когда выбраны все необходимые поля
    def accsess_count(button, count_dict):
        # Список без пркладки
        count_dict_nogasket = {}
        count_dict_nogasket.update(count_dict)
        del count_dict_nogasket['type_gasket']
        
        # Проверка значений на 'None'
        if all(val.get() not in ('None', "", None) for val in count_dict.values()):
            button.config(state="normal")
            
        elif (all ( val.get() not in ('None', "", None) for val in count_dict_nogasket.values() ) 
            and ( ('type_gasket' not in count_dict_nogasket) and (count_dict_nogasket['execution'].get() == 'J' or count_dict_nogasket['execution'].get() == 'RTJ')) ):
            button.config(state="normal")
            
        else:
            button.config(state="disable")
            
    # Ф-я блокировки кнопки если фланец 01 и PN >25
    def restrict_PN_entry(value):
        choice = selected_value.get()
        value = value.get()
        if value.isdigit() : 
            if int(value) > 25 and choice == "Тип 01(до PN 25)":
                pn_entry.state(["invalid"])
                confirm_button.configure(state="disabled")
                
            elif not value.isdigit():             
                pn_entry.state(["invalid"])
                confirm_button.configure(state="disabled")
                            
            else:
                pn_entry.state(["!invalid"])  
                pn_entry.configure(style="pn_entry.TEntry") 
                
        elif value == "":
            pn_entry.state(["!invalid"])
            pn_entry.configure(style="pn_entry.TEntry")
        
        else:
            pn_entry.state(["invalid"])
            confirm_button.configure(state="disabled")
        
    # Функция для расчёта по клику и возвращения значения Dimensions
    def click_count_butt():
        global rep_array, dimensions, report_text
        rep_array = counting(count_arg)
        print(type(count_arg))
        if type(rep_array[0]) == pd.DataFrame:
            if len(rep_array) == 3: 
                dimensions = rep_array[1]
                report_text = rep_array[2]
                table_list.append(report_text)
            elif len(rep_array) == 2: 
                dimensions = rep_array[0]
                report_text = rep_array[1]
                table_list.append(report_text)
            else:print("Ошибка ф-ии:  \"click_count_butt\"")
        
        else: 
            if None in rep_array:
                return
            
        
        # Выход из ф-и, если не найдены данные по фланцу
        if dimensions is None:
            return
        
        else:
            report_text = report_text.split('\n')
            # Условие разблокировки кнопки
                
            make_add_data_in_queue()
    
    # Ф-я для создания или дополнения очереди введёных для отчета данных
    def make_add_data_in_queue():
        global queue, queue_elements_list
        selection = None
        
        # ф-я изменнеия состояния кнопки "Сформировать отчёт", по наличию элементов в очереди
        def access_report_butt():
            if queue.size()!=0:
                get_report_butt.configure(state="normal")
            else: get_report_butt.configure(state="disabled") 
        
        # Если виджета нет, создает и добавляет первый элемент
        if not is_text.get():
            
            # Контейнер для очереди
            queue_frame = tk.Frame(root, bd=bd , relief="ridge", bg=main_bg)
            queue_frame.grid(row=1, column=2,  sticky="nsew", pady=35)
            
            queue_frame.columnconfigure(0, weight=1, uniform="cols")
            
            queue_frame.rowconfigure(0,weight=13)
            queue_frame.rowconfigure(1,weight=1)
            
            queue = tk.Listbox(queue_frame, font=("Arial", 10), selectmode=tk.EXTENDED, state="normal")
            queue.grid(row=0, column=0, sticky="nsew")
            
            # Создаём Scrollbar и прикрепляем к Listbox
            y_scrollbar = tk.Scrollbar(queue_frame, orient="vertical", command=queue.yview)
            y_scrollbar .grid(row=0, column=1, sticky="ns", pady=0)
            x_scrollbar = tk.Scrollbar(queue_frame, orient="horizontal", command=queue.xview)
            x_scrollbar.grid(row=1, column=0, columnspan=2, sticky="nwe", pady=0)

            # Настраиваем Listbox для работы со скроллом
            queue.config(yscrollcommand=y_scrollbar.set)
            queue.config(xscrollcommand=x_scrollbar.set)
            
            queue.bind("<<ListboxSelect>>", lambda *args: select_click()) 
            queue.bind("<Delete>", lambda *args: delete_select()) 
            
            queue.insert("end", report_text[2]+" "+report_text[3]+" "+report_text[0]+" "+report_text[1]+"\n") 
            queue_elements_list = [(rep_array)]
            
            # Кнопка "очистка очереди"
            unique_button_style("clear_queue")
            clear_queue_butt = ttk.Button(queue_frame, text="Очиcтить\nочередь", command=lambda *args :clear_queue(), state="normal", width=12, style="clear_queue.TButton")
            clear_queue_butt.grid(row=2, column=0, columnspan=2, sticky="n" , pady=(0, 20))
            
            is_text.set(True)
            
            # блокировка кнопки формирования отчета
            get_report_butt.configure(state="normal")
         
            
        # Если виджет есть, добавляет элемент в очередь
        elif is_text.get():
            queue.insert("end", report_text[2]+" "+report_text[3]+" "+report_text[0]+" "+report_text[1]+"\n")           
            queue_elements_list.append(rep_array)
            access_report_butt()
         
        # Ф-я обработки выбора эл-та в очереди 
        def select_click():
            nonlocal selection
            global selected_el
            selection = queue.curselection()
            if selection:
                selected_el = queue_elements_list[selection[0]]
                values = [queue.get(el) for el in selection]
                table_butt.configure(state="normal")
                queue.focus_set()
            else:
                table_butt.configure(state="disabled")
          
        # Ф-я удаления выбранного элемента в очереди
        def delete_select():
            nonlocal selection
            if selection != None:
                for idx in selection[::-1]:
                    del queue_elements_list[idx]
                    del table_list[idx]
            
                [queue.delete(el) for el in selection[::-1]] 
                access_report_butt()
                
        # Ф-я очистки всей очереди
        def clear_queue():
            # блокировка кнопки формирования отчета
            get_report_butt.configure(state="disabled")
            queue_elements_list.clear() 
            queue.delete(0, tk.END)
            table_list.clear()
                
        # Ф-я для копирования и вставки элементов из очереди
################################################################################ Написать ф-ю ################################################################################
                

    #=================================================== Раздел для фланец\межфланец ===================================================
    # Метка
    unique_label_style("Label_type_connect")
    Label_type_connect =ttk.Label(container, text="Выберите тип фланцевого соединения.", style="Label_type_connect.TLabel")
    Label_type_connect.grid(row=0, column=1, columnspan=2, padx=30, pady=(30, pad_butt_to_Label))

    # Две кнопки(Radiobutton)
    unique_radiobutton_style("flang_rb")
    flang_rb =ttk.Radiobutton(container, text="Фланцевый", variable=connection_type, value='1', width=14, style="flang_rb.TRadiobutton")
    flang_rb.grid(row=1, column=1)
    
    unique_radiobutton_style("interflang_butt")
    interflang_butt =ttk.Radiobutton(container, text="Межфланцевый", variable=connection_type, value='2',  width=14, style="interflang_butt.TRadiobutton")
    interflang_butt.grid(row=1, column=2)

    #=================================================== Раздел на наличие обтюратора (да\нет) ===================================================
    # Метка
    unique_label_style("Label_is_obtur")
    Label_is_obtur = ttk.Label(container, text="Выберите наличие обтюратора.", style="Label_is_obtur.TLabel")
    Label_is_obtur.grid(row=3, column=1, columnspan=2, padx=30, pady=(30, pad_butt_to_Label))

    # Кнопки
    unique_radiobutton_style("yes_rb")
    yes_rb = ttk.Radiobutton(container, text="Да", variable=is_obtur, value=1,  width=14, style="yes_rb.TRadiobutton")
    yes_rb.grid(row=4, column=1)
    
    unique_radiobutton_style("no_rb")
    no_rb = ttk.Radiobutton(container, text="Нет", variable=is_obtur, value=2,  width=14, style="no_rb.TRadiobutton")
    no_rb.grid(row=4, column=2)

    #=================================================== Раздел выбор типа фланца ===================================================    
    # Метка
    unique_label_style("flange_type_Label")
    flange_type_Label =ttk.Label(container, text="Выберите тип фланца.", style="flange_type_Label.TLabel")
    flange_type_Label.grid(row=5, column=1, columnspan=2, padx=30, pady=(10, 5))
    
    # Выпадающий список для типов фланцев
    unique_combobox_style("flange_combo")
    flange_combo = ttk.Combobox(container, textvariable=selected_value, state='readonly', style="flange_combo.TCombobox")
    flange_combo['values'] = ("Тип 01(до PN 25)", "Тип 11", "Slip-on", "Wellding Neck")
    flange_combo.bind("<<ComboboxSelected>>", selceted_flange_type)
    # Добавление обработчика(функции)
    flange_combo.bind("<<ComboboxSelected>>", lambda event: restrict_PN_entry(PN), add="+")
    flange_combo.set('None')
    flange_combo.grid(row=6, column=1, columnspan=2)

    #=================================================== Раздел выбор типа исполнения =================================================== 
    unique_label_style("execute_type_Label")
    execute_type_Label =ttk.Label(container, text="Выберите тип исполнения.", style="execute_type_Label.TLabel")
    execute_type_Label.grid(row=10, column=1, columnspan=2, padx=30, pady=(15, 5))
    
    # Выпадающий список с исполнениями
    unique_combobox_style("execution_combo")
    execution_combo = ttk.Combobox(container, textvariable=execution, state='disable', style="execution_combo.TCombobox")
    execution_combo.grid(row=11, column=1, columnspan=2, padx=10, pady=(0,pad_butt_to_Label))
    
    #=================================================== Раздел выбор прокладки =================================================== 
    unique_label_style("enter_Label")
    enter_Label = ttk.Label(container, text="Выберите тип прокладки", style="enter_Label.TLabel")
    enter_Label.grid(row=12, column=1, columnspan=2, padx=10, pady=(0,5))
    
    unique_radiobutton_style("pon_rb")
    pon_rb = ttk.Radiobutton(container, text="ПОН",  variable=type_gasket, value=1,  width=10, style="pon_rb.TRadiobutton")
    pon_rb.grid(row=13, column=1)
    
    unique_radiobutton_style("snp_rb")
    snp_rb = ttk.Radiobutton(container, text="СНП", variable=type_gasket, value=2,  width=10, style="snp_rb.TRadiobutton")
    snp_rb.grid(row=13, column=2)
    
    execution.trace_add("write", lambda *args: block_gasket(execution.get()))
    
    #=================================================== Раздел ввод DN и PN =================================================== 
    unique_label_style("PN_DN_Label")
    PN_DN_Label =ttk.Label(container, text="Введите DN, PN", style="PN_DN_Label.TLabel")
    PN_DN_Label.grid(row=14, column=1, columnspan=2, padx=10, pady=(20,5))
    
    # Поля для ввода
    ttk.Label(container, text="DN", style="PN_DN_Label.TLabel").grid(row=15, column=0, sticky="ne", pady=(5,0))
    # Задание стиля под поле
    unique_entry_style("dn_entry")
    dn_entry = ttk.Entry(container, textvariable=DN, width=14, style="dn_entry.TEntry")
    dn_entry.grid(row=15, column=1, sticky="w", padx=6, pady=(0,5))
    
    ttk.Label(container, text="PN", style="PN_DN_Label.TLabel").grid(row=16, column=0, sticky="ne", pady=(5,0))
    unique_entry_style("pn_entry")
    pn_entry = ttk.Entry(container, textvariable=PN, width=14, style="pn_entry.TEntry")
    pn_entry.grid(row=16, column=1, sticky="w", padx=6)
    
    DN.trace_add("write", lambda *args: check_dnpn_value(DN, "dn_entry.TEntry"))
    PN.trace_add("write", lambda *args: restrict_PN_entry(PN))
    
    #=================================================== Кнопка добавления данных в очередь для формирования отчета =================================================== 
    count_arg = {"connection_type":connection_type, "is_obtur":is_obtur, "standart":standart, "flange_type":flange_type, "execution":execution, "DN":DN, "PN":PN, "type_gasket":type_gasket}

    unique_button_style("confirm_button")
    confirm_button=ttk.Button(container, text="Подтвердить", command=click_count_butt, state="disabled", style="confirm_button.TButton")
    confirm_button.grid(row=17, column=1, pady=(20, 10))
    
    # Словарь для проверки условия, но без прокладки
    sub_dict = dict(count_arg)

    for val in sub_dict.values():
        val.trace_add("write", lambda *args: accsess_count(confirm_button, sub_dict))
    
    #=================================================== Кнопка для отображения данных по фланцам и эскизов =================================================== 
    unique_button_style("table_butt")
    table_butt = ttk.Button(container, text="Данные по фланцу", command=lambda *event: show_df_tree(selected_el, execution, flange_type), state="disabled", style="table_butt.TButton")
    table_butt.grid(row=17, column=2, pady=(20, 10))
    
    #=================================================== Кнопка для формирования отчета в Excel =================================================== 
    unique_button_style("get_report_butt")
    get_report_butt = ttk.Button(container, text="Сформировать отчёт", state="disabled", style="get_report_butt.TButton", command=lambda *args: execel_report(table_list))
    get_report_butt.grid(row=18, column=1, columnspan=2, pady=(10, 20))
    
    # Бесконечный цикл обработки событий
    root.mainloop()

if __name__ == "__main__":
    main()