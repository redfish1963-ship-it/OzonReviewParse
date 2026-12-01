"""
    Сбор сведений по артикулу на OZON
"""
import random
import time
import json
import os
from enum import nonmember

from playwright.sync_api import sync_playwright
import argparse

# ПАРАМЕТРЫ
parser = argparse.ArgumentParser(description="Парсинг отзывов в OZON.ru")

# 1. Обязательный параметр
parser.add_argument("sn", help="Артикул (ввод обязательный)")
# 2. Имя файла с результатами работы
parser.add_argument("filename", help="Имя файла с результатами работы", nargs="?", default = "result.json")
# 3. Имя файла с результатами работы
parser.add_argument("--iter_max", help="Mакс. количество итераций прокрутки", type=int, nargs="?", default = 100)

args = parser.parse_args()
# Артикул
sn = args.sn

file_name =  args.filename

# результат
RESULT = []

def scroll_until_visible(page, max_scrolls: int = 100):
    """
    Прокручивает страницу случайными шагами
    """

    attempt_max =10  # максимальное повторных попыток когда циклически следуют дубликаты
    #                  то есть поступает рекламмные блоки и страница не прокручивается
    #                  увеличение попыток более 4х ничего не дает - озон больше 100 отзывов
    #                  смотреть не позволяет
    attempt_empty_count = 0  # счетчик пустых попыток
    flag_dub_count = 0
    review_count = 0 # счетчик отзывов

    # крутилка цикла просмотра страницы
    for attempt in range(1, max_scrolls + 1):

        print( f" attempt={attempt}")
        # СМОТРЮ ВСЕ отзывы
        # немного подождем
        time.sleep(random.uniform(1, 3))
        # находим элемент с данными
        products = page.locator("[data-review-uuid]").all()
        attempt_count = 0
        dub_count = 0

        for index, product in enumerate(reversed(products), start=1):

            # 1. Считаем элементы внутри div.a5d5_5_7-a.a5d5_5_7-a1
            # Используем селектор по классам (пробелы заменяем на точки)
            target_items = product.locator(
                "div.a5d5_5_7-a.a5d5_5_7-a1 .a5d5_5_7-a8.undefined.a5d5_5_7-a9"
            )
            items_count = target_items.count()

            # 2. Достаем текст из .rpProduct_e0a внутри div.rpProduct_ea0
            text_locator = product.locator("div.rpProduct_ea0 .rpProduct_e0a")
            # Проверяем, существует ли элемент, чтобы код не упал с ошибкой
            if text_locator.count() > 0:
                text_value = text_locator.first.inner_text()
                text_value = text_value.strip()
            else:
                text_value = "Элемент не найден"

            # Получаем значение атрибута
            review_id = product.get_attribute("data-review-uuid")

            item = {
                "ID": review_id,
                "RATE": items_count,
                "TEXT": text_value
            }

            found_item = next((item for item in RESULT if item.get("ID") == review_id), None)

            if found_item != None:
                dub_count += 1 # счетчик дубликатов
                #print(f"Дубликат{dub_count}: {found_item}")
            else:
                review_count += 1
                attempt_count += 1 # счетчик записи
                print(f"ID: #{review_id} , RATE: {items_count} , TEXT: {text_value}" )
                RESULT.append(item)
                flag_dub_count = 0
            # product #
        # попытка пустая
        if attempt_count == 0:
            attempt_empty_count += 1 # наращиваю счетчик пустых попыток
        if dub_count == len(RESULT):
            flag_dub_count += 1

        print(f"Счетчик дубликатных попыток {flag_dub_count} ")

        # проверка того что интерфейс перестал прокручиваться
        if  flag_dub_count >= attempt_max:
            print(f"Дубликатных попыток более {attempt_max} ")
            return review_count

        # Генерируем случайное расстояние прокрутки по оси Y (в пикселях)
        # если цифры не очень большие, может показаться, что строки отзывов закончились
        scroll_y = random.randint(800, 1000)
        # Небольшое случайное смещение по X для большей естественности
        scroll_x = random.randint(-11, 11)

        # Крутим колесо мыши на количество пикселей
        page.mouse.wheel(scroll_x, scroll_y)

        # Делаем случайную паузу (в миллисекундах), имитируя чтение/просмотр
        pause_ms = random.randint(800, 2000)
        page.wait_for_timeout(pause_ms)
        ### iter ###
    #raise TimeoutError(f"Элемент '{selector}' не появился после {max_scrolls} прокруток.")

    return review_count

    #raise TimeoutError(f"Элемент '{selector}' не появился после {max_scrolls} прокруток.")
'''
***** MAIN  ******
'''
with sync_playwright() as p:

    # Используем launch_persistent_context и channel="chrome" для имитации обычного пользователя
    context = p.chromium.launch_persistent_context(
        # Папка для сохранения кук и сессии
        user_data_dir="./ozon_profile",

        # Запуск установленного Google Chrome
        channel="chrome",
        # Обязательно с графическим интерфейсом (или через Xvfb на сервере)
        headless=False,
        # Подавляем передачу флага --no-sandbox и флага автоматизации
        ignore_default_args=["--no-sandbox", "--enable-automation", "--disable-blink-features"],
        args=[
            "--disable-blink-features=AutomationControlled",  # Скрываем navigator.webdriver
            "--start-maximized",
        ],

        no_viewport=True
    )

    page = context.pages[0]
    page.goto("https://ozon.ru", wait_until="domcontentloaded")

    # Даем время пройти JS-проверку (антибот-заглушку), если она появится
    time.sleep(random.uniform(2, 5))

    # Находим поле поиска
    search_input = page.get_by_placeholder("Искать на Ozon")

    # Клик на поле для ввода
    search_input.click()
    # ждем 1-2 сек
    time.sleep(random.uniform(0.7, 1.2))

    # Посимвольный ввод текста с задержкой (100-200 мс на букву)
    search_input.press_sequentially(sn, delay=random.randint(100, 200))
    # Нажатие Enter для запуска поиска
    time.sleep(random.uniform(0.6, 1.3))
    search_input.press("Enter")

    # подождем немного чтобы "рассмотреть" картинку
    time.sleep(random.uniform(2, 5))
    print("")
    print(f"Артикул: {sn}")
    print(f"Имя файла: {file_name}")
    print(f"Mакс. количество итераций прокрутки: {args.iter_max}")
    print(f"Товар: {page.title()}")
    # запуск просмотра отзывов
    # Ищем элемент с атрибутом data-widget и его первый дочерний тег <a>
    link = page.locator('[data-widget="webSingleProductScore"] > a').first
    # Ждем появления элемента
    link.wait_for(state="visible")

    time.sleep(random.uniform(3, 5))
    link.click()

    find_flag = False
    # прокрутить страницу, результат показать
    res = scroll_until_visible(page, args.iter_max)

    print(f" Найдено {res} отзывов")
    path_name = "results"
    if not os.path.exists('test_dir'):
        os.mkdir('test_dir')


    full_file_name = os.path.join(path_name, file_name)
    with open(full_file_name, "w", encoding="utf-8") as file:
        json.dump(RESULT, file, ensure_ascii=False, indent=2)

    print(f"Результаты записаны в файл {full_file_name}")

    print(" Конец работы")
    context.close()

