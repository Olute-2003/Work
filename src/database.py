import os
import pymysql


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "Rahman-2003"),
    "database": os.getenv("MYSQL_DATABASE", "payroll_audit"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "charset": "utf8mb4"
}


# ============================================================
# CREATE DATABASE CONNECTION
# ============================================================

def get_connection():
    """
    Create and return a connection to the payroll_audit database.
    """

    try:
        connection = pymysql.connect(**DB_CONFIG)

        print("Successfully connected to MySQL.")
        return connection

    except pymysql.MySQLError as e:
        print(f"MySQL connection error: {e}")
        return None


# ============================================================
# TEST CONNECTION
# ============================================================

if __name__ == "__main__":

    connection = get_connection()

    if connection:

        print("Database: payroll_audit")

        connection.close()

        print("MySQL connection closed.")
