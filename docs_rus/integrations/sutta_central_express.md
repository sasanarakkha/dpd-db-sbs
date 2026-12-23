# Sutta Central Express

[SuttaCentral Express](https://suttacentral.express){target="_blank"} — быстрый минималистичный альтернативный интерфейс для [SuttaCentral.net](https://suttacentral.net){target="_blank"}. Он показывает английские переводы рядом с пали и позволяет искать слова палийских текстов в DPD. Есть также приложения, полностью работающие офлайн.

Его создаёт sankhato; он бесплатен и не содержит рекламы, учётных записей и встроенных покупок. Исходный код открыт и передан в общественное достояние по лицензии CC0.

![главный экран](../pics/sutta_central_express/main-view-light.png#only-light)
![главный экран](../pics/sutta_central_express/main-view-dark.png#only-dark)

## Sutta Central Express содержит

- библиотеку SuttaCentral с её английскими переводами
- поиск слов палийских текстов в DPD
- полные словарные страницы для любого слова, например [suttacentral.express/define/dhamma](https://suttacentral.express/define/dhamma){target="_blank"}
- приложения для Windows, Mac, Linux и Android, полностью работающие офлайн

Веб-адреса устроены так же, как на SuttaCentral.net. Замените `.net` на `.express` в любой ссылке на сутту на английском, и откроется та же страница. Например, `https://suttacentral.net/mn1/en/sujato` превращается в `https://suttacentral.express/mn1/en/sujato`.

## Установка

Для сайта ничего устанавливать не нужно. Откройте [suttacentral.express](https://suttacentral.express){target="_blank"} в любом браузере.

Приложений нет ни в одном магазине приложений. Скачайте версию для своего устройства из последнего релиза на [GitHub](https://github.com/benmneb/suttacentral-static/releases/latest){target="_blank"} или [Codeberg](https://codeberg.org/benmneb/suttacentral-static/releases/latest){target="_blank"}.

- **Windows**: запустите файл `.exe`. Когда появится сообщение «Windows protected your PC», нажмите «More info», затем «Run anyway».
- **Mac**: откройте файл `.dmg` для своего Mac — Apple Silicon или Intel. Если появится сообщение, что приложение нельзя открыть, так как разработчик не определён, перейдите в System Settings, Privacy & Security, нажмите «Open Anyway», затем «Open».
- **Linux**: скачайте файл `.AppImage` и запустите его.
- **Android** (7.0 или новее): скачайте APK `android_arm64`, который подходит почти всем телефонам и планшетам, выпущенным примерно с 2017 года. Если появится сообщение «App not installed», используйте APK `android_armv7` для старых 32-разрядных устройств. Когда будет запрошено разрешение, позвольте браузеру или файловому менеджеру «Install unknown apps». Если Play Protect предупредит о неизвестном разработчике, нажмите «More details», затем «Install anyway». Во время установки нужно около 1 ГБ свободного места.

На странице релиза есть также файл Kiwix ZIM и архив сайта. В примечаниях к релизу приведены контрольные суммы и PGP-подпись для проверки загруженных файлов.

## Использование офлайн

Приложения, файл Kiwix ZIM и архив сайта содержат весь сайт целиком. Каждый текст, перевод, словарная страница, поиск слова и поиск по сайту работают без подключения. Ничего дополнительно скачивать не нужно.

Самому сайту подключение необходимо.

## Обновления

Сайт пересобирается из данных SuttaCentral 1-го числа каждого месяца и при каждом новом релизе, поэтому при каждом посещении вы получаете последнюю сборку.

Приложения не обновляются сами. При каждой ежемесячной пересборке публикуются новые, поэтому скачивайте последнюю версию со страницы релиза. На Android новый APK устанавливается поверх старого и сохраняет ваше место в тексте.

## Поиск слова

Чтобы пользоваться DPD, откройте сутту, например [MN 1](https://suttacentral.express/mn1/en/sujato){target="_blank"}.

- Нажмите на значок глаза, **Text settings**, на панели в правом верхнем углу страницы (на мобильных устройствах — внизу).
- Отметьте **Root text** (или нажмите **V**), чтобы показать пали.
- Отметьте **Word lookup** (или нажмите **D**).

![включение поиска слов](../pics/sutta_central_express/turn-on-light.png#only-light)
![включение поиска слов](../pics/sutta_central_express/turn-on-dark.png#only-dark)

Щёлкните по любому палийскому слову. Откроется панель с его статьями DPD: значение, часть речи и конструкция. Стрелки переводят к предыдущему или следующему слову в тексте. Значок книги открывает полную словарную страницу этого слова.

![поиск слова](../pics/sutta_central_express/lookup-light.png#only-light)
![поиск слова](../pics/sutta_central_express/lookup-dark.png#only-dark)

Если слово является изменённой формой, таблица склонений DPD находит соответствующие заглавные слова. Если это составное слово или сандхи, деконструктор DPD разбивает его на части.

## Какой DPD используется

Для поиска используются данные DPD, поставляемые SuttaCentral и взятые из репозитория SuttaCentral на GitHub. DPD назван в справке панели, со ссылкой на сайт DPD.

## Смотрите также

[SuttaCentral Now](sutta_central_now.md) — тот же интерфейс от того же автора, со всеми языками SuttaCentral и без приложений.

## Помощь

- Связь и сообщения об ошибках: feedback@suttacentral.express
- [Трекер задач](https://todo.sr.ht/~benmneb/suttacentral-static){target="_blank"}
- [Исходный код](https://sr.ht/~benmneb/suttacentral-static){target="_blank"}
