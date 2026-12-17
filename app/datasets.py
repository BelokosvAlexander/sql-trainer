"""Учебные базы данных, на которых решаются задания.

Каждая база — отдельный файл SQLite в папке data/, открывается только на
чтение. Задания на изменение данных выполняются на копии базы в памяти.
Список баз хранится и в служебной базе (таблица datasets), чтобы темы
ссылались на него внешним ключом.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Dataset:
    slug: str
    title: str
    subtitle: str
    description: str
    file_name: str
    config_key: str
    sha256: str
    position: int
    schema_order: tuple[str, ...]
    source_url: str


DATASETS: dict[str, Dataset] = {
    "chinook": Dataset(
        slug="chinook",
        title="Chinook",
        subtitle="Музыкальный магазин",
        description=(
            "Цифровой музыкальный магазин: исполнители, альбомы, треки и жанры, "
            "плейлисты, покупатели, сотрудники и счета. 11 таблиц."
        ),
        file_name="chinook.db",
        config_key="CHINOOK_DATABASE",
        sha256="d6c11e2ccda2a36883af57f031f76fbd55e247f3be1710c4c8aaa72ec06a18cb",
        position=1,
        schema_order=(
            "artists",
            "albums",
            "genres",
            "media_types",
            "tracks",
            "playlists",
            "playlist_track",
            "employees",
            "customers",
            "invoices",
            "invoice_items",
        ),
        source_url="https://github.com/lerocha/chinook-database",
    ),
    "sakila": Dataset(
        slug="sakila",
        title="Sakila",
        subtitle="Прокат фильмов",
        description=(
            "Сеть пунктов проката DVD: фильмы, актёры и категории, копии дисков "
            "в двух магазинах, клиенты, аренды и платежи. 15 таблиц."
        ),
        file_name="sakila.db",
        config_key="SAKILA_DATABASE",
        sha256="0545a1694cc79dec56f3ced6c0b91aaf767f1dcfaed88976d3872dff21c60276",
        position=2,
        schema_order=(
            "film",
            "category",
            "film_category",
            "actor",
            "film_actor",
            "language",
            "inventory",
            "store",
            "staff",
            "customer",
            "rental",
            "payment",
            "address",
            "city",
            "country",
        ),
        source_url="https://github.com/jOOQ/sakila",
    ),
    "cinema": Dataset(
        slug="cinema",
        title="Кинотеатр",
        subtitle="Сеть кинотеатров",
        description=(
            "Наша собственная база в 3НФ: три кинотеатра, залы и места, фильмы и "
            "жанры, сеансы, зрители с уровнями лояльности, сотрудники с "
            "иерархией подчинения, билеты и отзывы. 12 таблиц, данные вымышлены."
        ),
        file_name="cinema.db",
        config_key="CINEMA_DATABASE",
        sha256="9d176f1ae5f5c634ca9bd27d714252aa6153ebc4f7dd2cbf7f1d93a8b97e3978",
        position=3,
        schema_order=(
            "cinemas",
            "halls",
            "seats",
            "films",
            "genres",
            "film_genres",
            "screenings",
            "tickets",
            "customers",
            "loyalty_levels",
            "employees",
            "reviews",
        ),
        source_url="",
    ),
}

DEFAULT_DATASET = "chinook"


def get_dataset(slug: str | None) -> Dataset:
    return DATASETS.get(slug or DEFAULT_DATASET, DATASETS[DEFAULT_DATASET])


def default_paths(data_dir: Path) -> dict[str, str]:
    """Пути к файлам баз для конфигурации приложения."""
    return {item.config_key: str(data_dir / item.file_name) for item in DATASETS.values()}
