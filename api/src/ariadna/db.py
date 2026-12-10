from psycopg_pool import ConnectionPool

from ariadna.config import DATABASE_URL

pool = ConnectionPool(DATABASE_URL, open=False)
