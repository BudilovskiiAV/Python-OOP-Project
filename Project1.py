import requests
from settings import token
import json
import time
from tqdm import tqdm


class CataasAPI:
    """
    Класс для работы с API сервиса CATAAS (Cat as a Service).
    1) Формирует запрос на получение от сервера 1 котика
    2) Возвращает url выданного сервером изображения с пользовательским текстом
    """

    def __init__(self, base_url='https://cataas.com/') -> None:
        self.url = base_url

    def get_cat_pic_url(self, text, pic_type='medium') -> str:
        # Получаем от сервера изображение 1 рандомного котика с заданным текстом
        get_cat_pic = requests.get(self.url + f'cat/says/{text}', params={'type': pic_type})

        # Возвращаем готовую ссылку изображения
        return get_cat_pic.request.url


class YandexDiskClient:
    """
    Класс для взаимодействия с API Яндекс.Диска. Инкапсулирует авторизацию и основные операции с файлами:
    1) Создает папку группы на личном Я.Диске в папке Netology,
    2) Загружаеет файлы по внешней ссылке
    3) Получает метаданные сохраненых картинок и сохраняет их в JSON файл.
    """

    def __init__(self, oauth_token):
        self.base_url = 'https://cloud-api.yandex.net/v1/disk/resources'
        self.headers = {'Authorization': 'OAuth ' + oauth_token}

    def create_folder(self, folder_path):
        # Подготавливаем папку на яндекс диске
        requests.put(self.base_url, params={'path': folder_path}, headers=self.headers)

    def upload_by_url(self, file_url, disk_path):
        # Сохраняем картинку с сервера по воздуху в Я.Диск
        return requests.post(f'{self.base_url}/upload', params={'url': file_url, 'path': disk_path}, headers=self.headers)

    def get_file_metadata(self, disk_path):
        # Запрашиваем метаданные для недавно переданного файла, указываем только самые необходимые данные в выводе
        json_metadata = requests.get(self.base_url, params={'path': disk_path, 'fields': 'name,path,size'}, headers=self.headers)
        return json_metadata.json()

    def upload_json(self, disk_path, data_list):
        # Запрашиваем от Я.Диска ссылку на загрузку json файла
        upload_url = requests.get(f'{self.base_url}/upload', params={'path': disk_path}, headers=self.headers)

        # Вытаскиваем из ответа Я.Диска саму ссылку
        upload_url_href = upload_url.json()["href"]

        # Делаем из списка json
        json_data = json.dumps(data_list, ensure_ascii=False, indent=2).encode('utf-8')

        # Отправляем json на Я.Диск
        return requests.put(upload_url_href, data=json_data)


class CatBackupManager:
    """
    Класс-менеджер сохранения изображений котиков на Яндекс.Диск.
    1) Связывает работу CataasAPI и YandexDiskClient: запрашивает текст у пользователя,
    2) скачивает серию картинок на Диск, собирает их метаданные и формирует итоговый отчёт.
    """

    def __init__(self, cat_api, yandex_client, folder_path='/Netology/PD-164/'):
        self.cat_api = cat_api
        self.yandex = yandex_client
        self.folder_path = folder_path

    def run(self):
        text = input('Введите текст для картинки: ')
        files_info = []

        self.yandex.create_folder(self.folder_path)

        # Задаем 5 запросов, устанавливаем статус бар
        for i in tqdm(range(5)):
            cat_pic_url = self.cat_api.get_cat_pic_url(text)
            file_path = f"{self.folder_path}{text}-Cat-{i}"

            download_response = self.yandex.upload_by_url(cat_pic_url, file_path)

            # Ждем пока картинка передастся на Я.Диск
            time.sleep(2)
            print(f'\nКартинка {text}-Cat-{i} успешно загружена на Я.Диск. Статус код: {download_response.status_code}')

            # Добавляем в список информацию о файле
            metadata = self.yandex.get_file_metadata(file_path)
            files_info.append(metadata)

        self.yandex.upload_json(f'{self.folder_path}metadata.json', files_info)
        print(f'Данные о картинках были успешно сохранены в metadata.json на Я.Диске')


if __name__ == '__main__':
    cat_service = CataasAPI()
    yd_service = YandexDiskClient(token)
    manager = CatBackupManager(cat_service, yd_service)
    manager.run()
