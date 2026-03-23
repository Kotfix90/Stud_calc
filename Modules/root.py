import tkinter as tk
from tkinter import ttk
from backend import get_resource_path
import os, tempfile, logging

# логгер
logger = logging.getLogger("logger")

# Цвет основного окона
main_bg="#1a1a1a"

root = tk.Tk()
root.configure(bg=main_bg)

icon = tk.PhotoImage(file=get_resource_path('Картинки\Логотип.png'), master=root)

# Создаём  объект стиль
style = ttk.Style()
style.theme_use('clam') 

# Ф-я стиль для Lable
def unique_label_style(style_name):
    style.configure(
        f"{style_name}.TLabel",
        background="Black",  # Цвет фона
        foreground="white",    # Цвет текста
    )

# Ф-я стиль для Radiobutton
def unique_radiobutton_style(style_name):
    style.configure(
        f"{style_name}.TRadiobutton",
        background="black",  # Цвет фона
        foreground="white",    # Цвет текста
        relief="solid", # Рамка
        borderwidth=2
    )

# Ф-я стиль для Button
def unique_button_style(style_name):
    style.configure(
        f"{style_name}.TButton",
        background="Black",  # Цвет фона
        foreground="white",    # Цвет текста
        fieldbackground="Black",  # Фон выпадающего списка
        darkcolor="Black",
        arrowcolor="white", # Цвет стрелки
    )

# Ф-я создания стиля полей
def unique_entry_style(style_name):
    style = ttk.Style()
    style.configure(
        f"{style_name}.TEntry",  # Имя вашего стиля
        foreground="white",            # Цвет текста
        fieldbackground="Black",    # Цвет фона
        insertcolor="white",           # Цвет курсора
        selectbackground="#1D1C1C",    # Цвет фона выделенного текста
        selectforeground="white",      # Цвет выделенного текста
        padding=5,                     # Отступы
        relief="solid",                # Стиль границы
        borderwidth=1                  # Толщина границы
    )
    # Настройки состояния
    style.map("pn_entry.TEntry", fieldbackground=[("invalid", "red")])

# Ф-я стиль для Combobox
def unique_combobox_style(style_name):
    style.configure(
        f"{style_name}.TCombobox",
        background="Black",  # Цвет фона
        foreground="white",    # Цвет текста
        fieldbackground="Black",  # Фон выпадающего списка
        darkcolor="Black",
        arrowcolor="white", # Цвет стрелки
    )
    # Настройки стиля для состояния "readonly" и "active"
    style.map(
        f"{style_name}.TCombobox",
        fieldbackground=[("readonly", "Black"), ("active", "#1D1C1C")],
        background=[("readonly", "Black"), ("active", "#1D1C1C")],
    )