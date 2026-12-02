import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()
conn = None


async def connect():
    global conn
    try:
        conn = await asyncpg.create_pool(
            database=os.getenv("p1"),
            user=os.getenv("u"),
            password=os.getenv("psw"),
            host= "localhost",
            port=5432,
        )
        print("connected ")
    except Exception as e:
        print("failed to connect to db:", e)


async def create_tables():
    try:
        await conn.execute("""
            create table if not exists vacancies (
                id serial primary key,
                title varchar(255) not null,
                company varchar(255) not null,
                salary int not null check (salary >= 0)
            );

            create table if not exists applications (
                id serial primary key,
                tg_id bigint not null,
                vacancy_id int not null references vacancies(id) on delete cascade,
                full_name varchar(255) not null,
                phone varchar(50) not null
            );
        """)
        print("tables r ready")
    except Exception as e:
        print("failed to create tables: ", e)


async def add_vacancy_db(title, company, salary):
    try:
        await conn.execute("""insert into vacancies (title, company, salary) values ($1, $2, $3)""", title,company,salary,)
        return True
    except Exception as e:
        print("smth went wrong", e)
        return False


async def get_vacancies():
    try:
        return await conn.fetch("select * from vacancies")
    except Exception as e:
        print("smth went wrong", e)
        return []


async def get_vacancy_info(vacancy_id):
    try:
        return await conn.fetchrow("select * from vacancies where id = $1", vacancy_id)
    except Exception as e:
        print("smth went wrong", e)
        return None


async def add_application_db(tg_id, vacancy_id, full_name, phone):
    try:
        await conn.execute("""insert into applications (tg_id, vacancy_id, full_name, phone) 
                           values ($1, $2, $3, $4)""",tg_id,vacancy_id,full_name,phone,)
        return True
    except Exception as e:
        print("snth went worng", e)
        return False


async def get_my_applications(tg_id):
    try:
        return await conn.fetch(""" select a.id, a.full_name, a.phone, v.title, v.company, v.salary 
                                from applications as a join vacancies as v on a.vacancy_id = v.id 
                                where a.tg_id = $1
                                order by tg_id desc""",tg_id,)
    except Exception as e:
        print("smth went worng", e)
        return []


async def delete_application_db(application_id, tg_id) :
    try:
        result = await conn.execute("delete applications where id = $1 and tg_id = $2",application_id,tg_id,)
        return result.endswith("1")
    except Exception as e:
        print("smth went worng", e)
        return False

