import xmlrpc.client
import sys
import time

url = "http://localhost:8069"
db = "odoo"
username = "admin"
password = "iqra123"

# Authenticate
common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
try:
    version = common.version()
    print(f"Odoo connected: {version}")
except Exception as e:
    print(f"Connection failed: {e}")
    sys.exit(1)

uid = common.authenticate(db, username, password, {})
if not uid:
    print("Authentication failed. Check username/password.")
    sys.exit(1)
print(f"Authenticated as user ID: {uid}")

# API endpoints
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

# Step 1: Install Accounting module if not installed
print("\nInstalling Accounting module...")
modules = models.execute_kw(db, uid, password, "ir.module.module", "search_read",
    [[("name", "=", "account")]],
    {"fields": ["id", "name", "state"]}
)

if modules:
    state = modules[0]["state"]
    if state == "uninstalled":
        module_id = modules[0]["id"]
        print(f"  Module found, installing (ID: {module_id})...")
        models.execute_kw(db, uid, password, "ir.module.module", "button_immediate_install", [[module_id]])
        print("  Accounting module installed!")
        time.sleep(5)  # Wait for installation
    elif state == "installed":
        print("  Accounting module already installed.")
    else:
        print(f"  Module state: {state}")
else:
    print("  ERROR: Accounting module not found!")
    sys.exit(1)

# Step 1: Find or create the customer (res.partner)
customer_name = "syeda test"
partners = models.execute_kw(db, uid, password, "res.partner", "search_read",
    [[["name", "=", customer_name]]],
    {"fields": ["id", "name"], "limit": 1}
)

if partners:
    partner_id = partners[0]["id"]
    print(f"Found customer: {customer_name} (ID: {partner_id})")
else:
    partner_id = models.execute_kw(db, uid, password, "res.partner", "create", [{
        "name": customer_name,
    }])
    print(f"Created customer: {customer_name} (ID: {partner_id})")

# Step 2: Find a revenue account (default is usually account 400000 or similar)
accounts = models.execute_kw(db, uid, password, "account.account", "search_read",
    [[("account_type", "=", "income_other")]],
    {"fields": ["id", "code", "name"], "limit": 1}
)

if accounts:
    account_id = accounts[0]["id"]
    print(f"Using account: {accounts[0]['code']} - {accounts[0]['name']} (ID: {account_id})")
else:
    # Fallback: get any account
    accounts = models.execute_kw(db, uid, password, "account.account", "search_read",
        [], {"fields": ["id", "code", "name"], "limit": 1}
    )
    if accounts:
        account_id = accounts[0]["id"]
        print(f"Using fallback account: {accounts[0]['code']} (ID: {account_id})")
    else:
        print("ERROR: No accounts found. Please install the accounting module.")
        sys.exit(1)

# Step 3: Find the invoice journal (sale journal)
journals = models.execute_kw(db, uid, password, "account.journal", "search_read",
    [[("type", "=", "sale")]],
    {"fields": ["id", "name", "code"], "limit": 1}
)
journal_id = journals[0]["id"] if journals else None
print(f"Using journal: {journals[0]['name'] if journals else 'default'} (ID: {journal_id})")

# Step 4: Create the invoice
journal_kw = {"journal_id": journal_id} if journal_id else {}

invoice_id = models.execute_kw(db, uid, password, "account.move", "create", [{
    "move_type": "out_invoice",
    "partner_id": partner_id,
    "invoice_date": "2026-04-13",
    "invoice_line_ids": [(0, 0, {
        "name": "Service Invoice",
        "quantity": 1,
        "price_unit": 300.00,
        "account_id": account_id,
    })],
    **journal_kw
}])
print(f"Created invoice ID: {invoice_id}")

# Step 5: Confirm/post the invoice (optional)
models.execute_kw(db, uid, password, "account.move", "action_post", [[invoice_id]])
print(f"Invoice {invoice_id} has been posted successfully!")

# Step 6: Get invoice number
invoices = models.execute_kw(db, uid, password, "account.move", "read",
    [[invoice_id]], {"fields": ["name", "amount_total", "state"]}
)
print(f"\nInvoice Details:")
print(f"  Number: {invoices[0]['name']}")
print(f"  Total: ${invoices[0]['amount_total']}")
print(f"  State: {invoices[0]['state']}")
