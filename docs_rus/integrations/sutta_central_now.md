# Sutta Central Now

[SuttaCentral Now](https://suttacentral.now){target="_blank"} — быстрый минималистичный альтернативный интерфейс для [SuttaCentral.net](https://suttacentral.net){target="_blank"}. Он показывает всю библиотеку SuttaCentral в виде лёгких веб-страниц и позволяет искать палийские слова в DPD. Поиск работает даже при выключенном JavaScript.

Его создаёт sankhato; он бесплатен и не содержит рекламы и учётных записей. Исходный код открыт и передан в общественное достояние по лицензии CC0.

## Sutta Central Now содержит

- всю библиотеку SuttaCentral: корневые тексты, все доступные переводы, а также путеводители, статьи и другие страницы сайта
- поиск слов палийских текстов в DPD
- полные словарные страницы для любого слова, например [suttacentral.now/define/dhamma](https://suttacentral.now/define/dhamma){target="_blank"}
- чисто текстовую версию для текстовых браузеров на [txt.suttacentral.now](https://txt.suttacentral.now){target="_blank"}

Веб-адреса устроены так же, как на SuttaCentral.net. Замените `.net` на `.now` в любой ссылке SuttaCentral, и откроется та же страница. Например, `https://suttacentral.net/mn1/pli/ms` превращается в `https://suttacentral.now/mn1/pli/ms`.

Чтобы ссылки suttacentral.net автоматически открывались на suttacentral.now, установите расширение SuttaCentral Redirect для [Chrome](https://chromewebstore.google.com/detail/suttacentral-redirect/noaddajdfegpjfgpmbhcbahofgkceaan){target="_blank"} или [Firefox](https://addons.mozilla.org/firefox/addon/suttacentral-redirect/){target="_blank"}.

## Установка

Устанавливать ничего не нужно. Откройте [suttacentral.now](https://suttacentral.now){target="_blank"} в любом браузере. По словам автора, старые компьютеры и телефоны при слабом сигнале тоже справляются. Сайту нужно подключение. На его странице [Use offline](https://suttacentral.now/offline){target="_blank"} есть ссылки на загрузки для чтения SuttaCentral офлайн.

Это сайт, поэтому при каждом посещении вы получаете последнюю версию.

## Поиск слова

Чтобы пользоваться DPD, откройте сутту, например [MN 1](https://suttacentral.now/mn1/en/sujato){target="_blank"}.

- Нажмите на значок глаза, **Text settings**, на панели в правом верхнем углу страницы (на мобильных устройствах — внизу).
- Отметьте **Root text** (или нажмите **V**), чтобы показать пали. На странице только на пали, например [MN 1 на пали](https://suttacentral.now/mn1/pli/ms){target="_blank"}, пропустите этот шаг.
- Отметьте **Word lookup** (или нажмите **D**).
- При выключенном JavaScript поставьте галочки и нажмите **Apply**.

Щёлкните по любому палийскому слову. При включённом JavaScript откроется панель с его статьями DPD. Стрелки переводят к предыдущему или следующему слову. Без JavaScript статьи показываются в панели внизу страницы.

В каждой статье показаны значение, часть речи и конструкция. Значок книги открывает полную словарную страницу этого слова.

Если слово является изменённой формой, таблица склонений DPD находит соответствующие заглавные слова. Если это составное слово или сандхи, деконструктор DPD разбивает его на части. Поиск работает только с латиницей.

## Какой DPD используется

Для английского языка используются данные DPD, поставляемые SuttaCentral и взятые из репозитория SuttaCentral на GitHub. DPD назван в справке панели, со ссылкой на сайт DPD.

Для испанского, китайского, португальского, индонезийского и нидерландского языков используются собственные словари SuttaCentral на этих языках. Если какого-то слова в них нет, поиск обращается к английскому DPD.

## Смотрите также

[SuttaCentral Express](sutta_central_express.md) — тот же интерфейс от того же автора, только с английскими переводами и с приложениями, работающими офлайн.

## Помощь

- Связь и сообщения об ошибках: feedback@suttacentral.now
- [Трекер задач](https://todo.sr.ht/~benmneb/suttacentral-ssr){target="_blank"}
- [Исходный код](https://sr.ht/~benmneb/suttacentral-ssr){target="_blank"}
