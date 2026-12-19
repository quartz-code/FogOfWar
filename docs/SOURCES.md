# Сероцк, октябрь 1944. Происхождение данных

- [WIG, Zegrze P39 S32 B, 1:25 000](https://fbc.pionier.net.pl/en/publication/b57dcc6af8707f509a94), в каталоге Domena Publiczna. Каталог доступен, каталог сканов mapywig вернул 503. Лист не оцифрован в проекте.
- [Карта положения восточнее Нарева, 16 сентября 1944, дело 363](https://wwii.germandocsinrussia.org/ru/nodes/7748), доступна библиографическая запись. Право на перепубликацию скана не подтверждено, скан и позиции войск не переносились.
- [Tomaszewicz, 1969](https://doi.org/10.5586/asbp.1969.034) и [60 lat Jeziora Zegrzyńskiego](https://repozytorium.uw.edu.pl/handle/item/134702). Использован факт подпора реки в 1963 году, без воспроизведения иллюстраций или текста. Не нанесены водохранилище, плотина, современный канал и автомагистрали.
- Из [открытых данных Mapzen](https://registry.opendata.aws/terrain-tiles/) получены Skadi N52E020 и N52E021. [Условия атрибуции](https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Europe terrain data produced using Copernicus data and information funded by the European Union - EU-DEM layers. Global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. [USGS SRTM](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm). Высоты преобразованы для художественной отмывки. Современная модель не показывает прежнее дно, на пойме детализация условная.
- OpenStreetMap (ODbL) не импортирован из-за различий эпох. Топонимы и положение поселений ориентировочны. Русла, острова, леса, дороги, строения, состояние переправ и игровые локации являются авторской реконструкцией. Это игровая карта, без претензии на архивную или навигационную точность.

## Интерфейс

PT Serif и IBM Plex Sans через Fontsource (SIL Open Font License), Lucide (ISC, часть Feather MIT), MapLibre GL JS (BSD-3-Clause). Тексты лицензий распространяются с пакетами. Роза ветров, оформление карты и алгоритмы стилизации разработаны для проекта.

## Проверки для трёхмерного листа

| Источник | Время и масштаб | Условия и применение |
|---|---|---|
| [Mapster](https://igrek.amzp.pl/) и [MapyWIG](https://maps.mapywig.org/) | Довоенные листы P38 S32 H Serock, I Somianka, P39 S32 A Wieliszew, B Zegrze и D Jabłonna, серия 1:25 000 | Оба каталога вернули 503. В [KPBC](https://kpbc.umk.pl/dlibra/publication/212007) найден индекс Zegrze, доступ к карточке ограничен проверкой браузера. Годы отдельных изданий, права на остальные листы и совмещение не подтверждены. |
| [Geoportal](https://www.geoportal.gov.pl/) | Современные польские NMT и ортофото, шаг по листам не проверен | Прокси отклонил адрес. Права на конкретные материалы не проверены, данных в сборке нет. |
| [Skadi N52E021](https://s3.amazonaws.com/elevation-tiles-prod/skadi/N52/N52E021.hgt.gz) | Современная компиляция, сетка 1 угловая секунда, на широте участка около 19 × 31 м | Условия Joerd выше. Единственный исходный растр высот финальной сцены. Надёжен для общей формы склона. Низкая уверенность у воды. SHA256 e52c8d7a0348cc8bbe1f3732c4b3abb0cbd3d231619196cb32d321efcc887bce. |
| [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) | Современная модель GLO-30 и GLO-90 | Каталог доступен, лицензия Copernicus DEM для конкретного продукта. Альтернатива для сравнения, напрямую не скачивалась. |
| [OSM](https://www.openstreetmap.org/copyright) | Современные векторы переменной точности | ODbL 1.0, страница доступна. Проект не использует производную базу OSM. |

Документально обоснованы существование реки и отсутствие водохранилища в октябре 1944. Общая ориентация и перепад высот следуют DEM. Траектория русла, ширина, остров и растительность интерпретированы авторами. Внутренние границы угодий, дороги, крыши и все названия игровых точек условны. Проверки отдельных дворов по аэрофотосъёмке 1944 года нет. Географическая привязка слоя не удостоверяет существование этих объектов.
