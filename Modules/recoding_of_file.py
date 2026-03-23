import pandas as pd
import os
import sys
import csv
import math
import signal
import chardet

def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

data = get_resource_path("ГОСТ33259\тип 11(база).csv")
#data = get_resource_path("ГОСТ33259\Книга1.csv")

# Определяем кодировку файла
with open(data, 'rb') as file:
    result = chardet.detect(file.read())

encoding = result

print(encoding)

src = r"ГОСТ33259\тип 11(база).csv"
dst = src.split('.')
dst = (dst[0]+"(UTF-8)."+dst[1])

print(dst)
#функция перекодировки в UTF-8
def decode_utf_8(src, dst):
    # читаем байты и пытаемся декодировать как UTF-8, иначе cp1251, иначе chardet
    raw = open(src, "rb").read()
    try:
        text = raw.decode("utf-8")           # уже UTF-8 без BOM
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp1251")      # частый случай для кириллицы из Excel
        except UnicodeDecodeError:
            enc = chardet.detect(raw)["encoding"] or "cp1251"
            text = raw.decode(enc, errors="replace")

    # сохраняем в UTF-8 **с BOM** (Excel распознаёт кириллицу без вопросов)
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        f.write(text)

    print("Сохранено:", os.path.abspath(dst))
decode_utf_8(src,dst)

