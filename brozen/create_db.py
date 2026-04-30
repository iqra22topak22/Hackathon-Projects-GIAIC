import xmlrpc.client
import sys

url = "http://localhost:8069"
master_password = "admin"
db_name = "odoo"

print("Creating Odoo database...")
db = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/db")
try:
    db.create_database(master_password, db_name, True, "en_US", "iqra123")
    print("Database created successfully!")
    print("Waiting for initialization...")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
