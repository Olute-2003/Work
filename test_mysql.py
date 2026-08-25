import mysql.connector
from mysql.connector import Error

print("Connecting to MySQL...")

password = input("Enter MySQL root password: ")

try:
    connection = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password=password,
        use_pure=True
    )

    print("Connection object created.")

    if connection.is_connected():
        print("SUCCESS: Python connected to MySQL!")

        cursor = connection.cursor()
        cursor.execute("SELECT VERSION()")

        version = cursor.fetchone()[0]

        print("MySQL version:", version)

        cursor.close()
        connection.close()

        print("Connection closed successfully.")

except Error as error:
    print("MYSQL CONNECTION ERROR:")
    print(error)