"""
    Сбор сведений по артикулу на OZON
"""
import random
import time
import json
import os
from playwright.sync_api import sync_playwright


#sn ="1648997068" # приманка
sn = "5701395646"

# результат
RESULT = []

def scroll_until_visible(page, selector: str, max_scrolls: int = 30):
    """
    Прокручивает страницу случайными шагами колеса мыши,
    пока элемент не появится в DOM и не станет видимым.
    """
    target = page.locator(selector)
    review_count = 0
    find_flag = False
    for attempt in range(1, max_scrolls + 1):
        # Проверяем, появился ли элемент (count > 0 значит есть в DOM)
        if target.count() > 0 and target.first.is_visible():
            print(f"Элемент '{selector}' найден на попытке №{attempt}!")
            # Плавно доводим элемент в центр экрана
            #target.first.scroll_into_view_if_needed()
            # дальше не крутить
            find_flag = True
            #return target.first

        # СМОТРЮ ВСЕ отзывы
        # немного подождем
        time.sleep(random.uniform(1, 2))

        # найти div cо списком отзывов

        #products = page.locator("div.rpProduct_ae").all()

        products = page.locator('[data-widget="webListReviews"] > *').nth(1).all()
        #products = page.locator('[data-widget="webListReviews"]')
        #print(products.all_inner_texts())
        #print(products.inner_html())
        #products2 = page.locator(products.nth(1)).first
        #print(products2)


        for index, product in enumerate(products, start=1):

            print(product.inner_html())
            # 1. Считаем элементы внутри div.a5d5_5_7-a.a5d5_5_7-a1
            # Используем селектор по классам (пробелы заменяем на точки)
            target_items = product.locator(
                "div.a5d5_5_7-a.a5d5_5_7-a1 .a5d5_5_7-a8.undefined.a5d5_5_7-a9"
            )
            items_count = target_items.count()
            review_count = review_count + 1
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

            print(
                f"ID: #{review_id} , RATE: {items_count} , TEXT: {text_value}"
            )

            item = {
                "ID": review_id,
                "RATE": items_count,
                "TEXT": text_value
            }
            RESULT.append(item)

        if find_flag:
            return  review_count
        # Генерируем случайное расстояние прокрутки по оси Y (в пикселях)
        scroll_y = random.randint(300, 700)
        # Небольшое случайное смещение по X для большей естественности
        scroll_x = random.randint(-15, 15)

        # Крутим колесо мыши
        page.mouse.wheel(scroll_x, scroll_y)

        # Делаем случайную паузу (в миллисекундах), имитируя чтение/просмотр
        pause_ms = random.randint(600, 2000)
        page.wait_for_timeout(pause_ms)

    return review_count

    #raise TimeoutError(f"Элемент '{selector}' не появился после {max_scrolls} прокруток.")

'''
                        MAIN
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

    #print(search_input)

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

    # запуск просмотра отзывов
    # Ищем элемент с атрибутом data-widget и его первый дочерний тег <a>
    link = page.locator('[data-widget="webSingleProductScore"] > a').first
    # Ждем появления элемента
    link.wait_for(state="visible")
    #print("link=", link)
    time.sleep(random.uniform(3, 5))
    link.click()

    # прокрутить страницу, результат показать
    res = scroll_until_visible(page, selector=".tsBody400Small", max_scrolls=30)

    print(f" Найдено {res} отзывов")
    path_name = "results"
    if not os.path.exists('test_dir'):
        os.mkdir('test_dir')

    file_name =  "results.json"
    full_file_name = os.path.join(path_name, file_name)
    with open(full_file_name, "w", encoding="utf-8") as file:
        json.dump(RESULT, file, ensure_ascii=False, indent=2)

    # ждать 10
    #page.wait_for_timeout(10000)

    print(f" Конец работы {page.title()}")
    context.close()