# Sakila Database

Учебная база Sakila (сеть пунктов проката DVD) изначально создана Майком
Хиллиером (Mike Hillyer) для MySQL. В проекте используется порт для SQLite
из репозитория jOOQ: https://github.com/jOOQ/sakila (каталог `sqlite-sakila-db`).

Файл `sakila.db` собран из `sqlite-sakila-schema.sql` и
`sqlite-sakila-insert-data.sql` без изменения данных. При сборке:

- убраны служебные триггеры `*_trigger_ai/au`, которые перезаписывали
  `last_update` текущим временем, и пустая таблица `film_text`;
- представления (`customer_list`, `film_list` и др.) не переносились;
- столбцу `last_update` задано значение по умолчанию `CURRENT_TIMESTAMP`,
  как в оригинальной версии для MySQL;
- тип `BLOB SUB_TYPE TEXT` у `film.description` заменён на `TEXT`.

В порте jOOQ у всех адресов пустые поля `district` и `phone`, поэтому
задания эти поля не используют.

Лицензия репозитория jOOQ/sakila — BSD 2-Clause:

Copyright (c) 2021, jOOQ Object Oriented Querying
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
