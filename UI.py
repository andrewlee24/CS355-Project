
import hashlib
import hmac
import os
from pathlib import Path
import subprocess
import sys
import customtkinter as ctk
import sqlite3

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("gold")
APP_FONT = ("Arial", 12)

# Change this to the dashboard script's filename (in the same folder as UI.py).
DASHBOARD_FILE = "Dashboard.py"

# Creating the database table and preserving existing email values as usernames.
def initialize_user_database(db_connection):
	db_connection.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name TEXT,
                    last_name TEXT,
                    username TEXT UNIQUE,
                    password TEXT
                )''')
	columns = {
		row[1] for row in db_connection.execute("PRAGMA table_info(users)")
	}
	if "email" in columns and "username" not in columns: #Accidentally created a column named "email" instead of "username"
		db_connection.execute("ALTER TABLE users RENAME COLUMN email TO username")
	db_connection.commit()


connection = sqlite3.connect(Path(__file__).resolve().with_name("users.db"))
initialize_user_database(connection) #Establish the database


# Password hashing and verification functions
def hash_password(password):
	salt = os.urandom(16)
	password_hash = hashlib.pbkdf2_hmac(
		"sha256",
		password.encode("utf-8"),
		salt,
		310_000,
	)
	return f"pbkdf2_sha256${salt.hex()}${password_hash.hex()}"

#Verify the password against the stored hash
def verify_password(password, stored_hash):
	try:
		algorithm, salt_hex, hash_hex = stored_hash.split("$", 2)
		if algorithm != "pbkdf2_sha256":
			return False
		salt = bytes.fromhex(salt_hex)
		expected_hash = bytes.fromhex(hash_hex)
	except ValueError:
		return False

	actual_hash = hashlib.pbkdf2_hmac(
		"sha256",
		password.encode("utf-8"),
		salt,
		310_000,
	)
	return hmac.compare_digest(actual_hash, expected_hash)


#creating a new user in the database.
def create_user(first_name, last_name, username, password):
	try:
		connection.execute(
			"INSERT INTO users (first_name, last_name, username, password) "
			"VALUES (?, ?, ?, ?)",
			(first_name, last_name, username, hash_password(password)),
		)
		connection.commit()
	except sqlite3.IntegrityError:
		connection.rollback()
		return False
	return True


#Validating the user credentials against the database.
def authenticate_user(username, password):
	user = connection.execute(
		"SELECT first_name, last_name, username, password FROM users WHERE username = ?",
		(username,),
	).fetchone()
	if user is None or not verify_password(password, user[3]):
		return None
	return user[:3]


def launch_dashboard():
	dashboard_path = Path(__file__).resolve().parent / DASHBOARD_FILE
	if not dashboard_path.is_file():
		return f"Dashboard file '{DASHBOARD_FILE}' was not found."

	try:
		subprocess.Popen(
			[sys.executable, str(dashboard_path)],
			cwd=str(dashboard_path.parent),
		)
	except OSError as error:
		return f"Could not launch dashboard: {error}"
	return None


def show_popup():
	popup = ctk.CTk()
	popup.title("Login/Register") # Set the title of the popup window
	popup.geometry("300x300") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	ctk.CTkLabel(popup, text="Thank you for using our application!", font=APP_FONT).pack(expand=True)
	ctk.CTkLabel(popup, text="Please login using your credentials.", font=APP_FONT).pack(expand=False)
	ctk.CTkLabel(popup, text="If you don't have an account, please register.", font=APP_FONT).pack(expand=True)


	open_btn = ctk.CTkButton(
		popup, text="Login", command=lambda: login_popup(popup), font=APP_FONT
	)
	open_btn.pack(pady=(10, 5))

	open_btn = ctk.CTkButton(
		popup, text="Register", command=lambda: register_popup(popup), font=APP_FONT
	)
	open_btn.pack(pady=(5, 5))
	
	ctk.CTkButton(popup, text="Close", command=popup.destroy, font=APP_FONT).pack(pady=(0, 15)) # Button

	popup.mainloop()

def register_popup(parent):
	popup = ctk.CTkToplevel(parent)
	popup.title("Register") # Set the title of the popup window
	popup.geometry("500x600") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	button_frame = ctk.CTkFrame(popup, fg_color="transparent")
	button_frame.pack(side="bottom", fill="x", padx=20, pady=15)
	form_frame = ctk.CTkFrame(popup, fg_color="transparent")
	form_frame.pack(fill="both", expand=True, padx=20, pady=(15, 5))

	ctk.CTkLabel(form_frame, text="Please enter your registration details.", font=APP_FONT).pack(pady=10)

	ctk.CTkLabel(form_frame, text="First Name:", font=APP_FONT).pack(expand=False)
	first_name_entry = ctk.CTkEntry(form_frame, font=APP_FONT)
	first_name_entry.pack(expand=False)

	ctk.CTkLabel(form_frame, text="Last Name:", font=APP_FONT).pack(expand=False)
	last_name_entry = ctk.CTkEntry(form_frame, font=APP_FONT)
	last_name_entry.pack(expand=False)

	ctk.CTkLabel(form_frame, text="Username:", font=APP_FONT).pack(expand=False)
	username_entry = ctk.CTkEntry(form_frame, font=APP_FONT)
	username_entry.pack(expand=False)

	ctk.CTkLabel(form_frame, text="Password:", font=APP_FONT).pack(expand=False)
	password_entry = ctk.CTkEntry(form_frame, show="*", font=APP_FONT)
	password_entry.pack(expand=False)

	ctk.CTkLabel(form_frame, text="Confirm Password:", font=APP_FONT).pack(expand=False)
	confirm_password_entry = ctk.CTkEntry(form_frame, show="*", font=APP_FONT)
	confirm_password_entry.pack(expand=False)

	show_passwords = ctk.BooleanVar(master=popup, value=False)

	def toggle_password_visibility():
		show = "" if show_passwords.get() else "*"
		password_entry.configure(show=show)
		confirm_password_entry.configure(show=show)

	ctk.CTkCheckBox(
		form_frame,
		text="Show passwords",
		variable=show_passwords,
		command=toggle_password_visibility,
		font=APP_FONT,
	).pack()


	password_status = ctk.CTkLabel(form_frame, text="", font=APP_FONT)
	password_status.pack()


	def register():
		first_name = first_name_entry.get().strip()
		last_name = last_name_entry.get().strip()
		username = username_entry.get().strip().lower()
		password = password_entry.get()
		confirm_password = confirm_password_entry.get()

		if not all((first_name, last_name, username, password, confirm_password)):
			password_status.configure(text="Please fill in all fields.", text_color="red")
			return
		if password != confirm_password:
			password_status.configure(text="Passwords do not match. Please try again.", text_color="red")
			return
		if not create_user(first_name, last_name, username, password):
			password_status.configure(text="That username is already taken.", text_color="red")
			return

		popup.destroy()
		login_popup(parent)

	ctk.CTkButton(button_frame, text="Register", command=register, font=APP_FONT).pack(
		side="left", expand=True, fill="x", padx=(0, 5)
	)
	ctk.CTkButton(button_frame, text="Close", command=popup.destroy, font=APP_FONT).pack(
		side="left", expand=True, fill="x", padx=(5, 0)
	) # Button

	popup.mainloop()
#
#def show_dashboard(parent):
   # from datetime import date
   # from decimal import Decimal, InvalidOperation
#
   # dashboard = ctk.Toplevel(parent)
   # dashboard.title("Dashboard")
   # dashboard.geometry("650x650")
#
   # transactions = []
#
   # def read_fields():
   #     date_text = date_entry.get().strip()
   #     try:
   #         transaction_date = date.fromisoformat(date_text)
   #         if transaction_date.isoformat() != date_text:
   #             raise ValueError
   #     except ValueError:
   #         status_label.config(text="Enter a valid date in YYYY-MM-DD format.", fg="red")
   #         return None
#
   #     try:
   #         amount = Decimal(amount_entry.get().strip())
   #         if not amount.is_finite() or amount <= 0:
   #             raise ValueError
   #         rounded_amount = amount.quantize(Decimal("0.01"))
   #         if amount != rounded_amount:
   #             raise ValueError
   #     except (InvalidOperation, ValueError):
   #         status_label.config(text="Enter a positive amount like 25.50.", fg="red")
   #         return None
#
   #     description = description_entry.get().strip()
   #     return transaction_date, description, rounded_amount
#
   # def refresh_dashboard():
   #     income = Decimal("0.00")
   #     spending = Decimal("0.00")
   #     history.delete(0, ctk.END)
#
   #     for kind, (transaction_date, description, amount) in transactions:
   #         if kind == "Expense":
   #             spending += amount
   #             sign = "-"
   #         else:
   #             income += amount
   #             sign = "+"
#
   #         label = description or kind
   #         history.insert(ctk.END, f"{transaction_date}   {label}   {sign}${amount:,.2f}")
#
   #     income_label.config(text=f"Income: ${income:,.2f}")
   #     spending_label.config(text=f"Spending: ${spending:,.2f}")
   ##     remaining_label.config(text=f"Remaining: ${income - spending:,.2f}")
#
   # def reset_fields():
   #     date_entry.delete(0, ctk.END)
   #     date_entry.insert(0, date.today().isoformat())
   #     description_entry.delete(0, ctk.END)
   #     amount_entry.delete(0, ctk.END)
#
   # def add_transaction(kind):
   #     fields = read_fields()
   #     if fields is None:
   #         return
#
   #     transactions.insert(0, (kind, fields))
   #     refresh_dashboard()
   #     reset_fields()
   #     status_label.config(text=f"{kind} added.", fg="green")
#
   # def load_selected_transaction(_event):
   #     selected = history.curselection()
   #     if not selected:
   #         return
#
   #     kind, (transaction_date, description, amount) = transactions[selected[0]]
   #     date_entry.delete(0, ctk.END)
   #     date_entry.insert(0, transaction_date.isoformat())
   #     description_entry.delete(0, ctk.END)
   #     description_entry.insert(0, description)
   #     amount_entry.delete(0, ctk.END)
   #     amount_entry.insert(0, f"{amount:.2f}")
   #     status_label.config(
   #         text=f"{kind} selected. Edit the fields and click Save Changes.",
   #         fg="black",
   #     )
#
   # def save_changes():
   #     selected = history.curselection()
   #     if not selected:
   #         status_label.config(text="Select a transaction to edit.", fg="red")
   #         return
#
   #     fields = read_fields()
   #     if fields is None:
   #         return
#
   #     index = selected[0]
   #     kind, _ = transactions[index]
   #     transactions[index] = (kind, fields)
   #     refresh_dashboard()
   #     reset_fields()
   #     status_label.config(text="Changes saved for this session.", fg="green")
#
   # def delete_selected():
   #     selected = history.curselection()
   #     if not selected:
   #         status_label.config(text="Select a transaction to delete.", fg="red")
   #         return
#
   #     del transactions[selected[0]]
   #     refresh_dashboard()
   #     reset_fields()
   #     status_label.config(text="Transaction deleted.", fg="green")
#
   # ctk.CTkLabel(dashboard, text="Budget Dashboard", font=("Arial", 20)).pack(pady=15)
#
  #  income_label = ctk.Label(dashboard, text="Income: $0.00")
  #  income_label.pack()
  #  spending_label = ctk.Label(dashboard, text="Spending: $0.00")
  #  spending_label.pack()
  #  remaining_label = ctk.Label(dashboard, text="Remaining: $0.00")
   # remaining_label.pack()
#
   # ctk.Label(dashboard, text="Date (YYYY-MM-DD)").pack(pady=(15, 0))
   # date_entry = ctk.Entry(dashboard)
   # date_entry.pack(pady=4)
#
   # ctk.Label(dashboard, text="Description (optional)").pack()
   # description_entry = ctk.Entry(dashboard, width=35)
   # description_entry.pack(pady=4)
#
   # ctk.Label(dashboard, text="Amount").pack()
   # amount_entry = ctk.Entry(dashboard)
   # amount_entry.pack(pady=4)
#
   # add_buttons = ctk.Frame(dashboard)
   # add_buttons.pack(pady=5)
   # ctk.Button(
   #     add_buttons, text="Add Paycheck", command=lambda: add_transaction("Paycheck")
   # ).pack(side=ctk.LEFT)
   # ctk.Button(
  #      add_buttons, text="Add Expense", command=lambda: add_transaction("Expense")
  #  ).pack(side=ctk.LEFT)
#
  #  status_label = ctk.Label(dashboard, text="")
  #  status_label.pack(pady=5)
#
  #  ctk.Label(dashboard, text="Transaction History").pack(pady=(10, 5))
  #  history = ctk.Listbox(dashboard, height=6, width=60, exportselection=False)
  #  history.pack()
  #  history.bind("<<ListboxSelect>>", load_selected_transaction)
#
  #  edit_buttons = ctk.Frame(dashboard)
  #  edit_buttons.pack(pady=5)
  #  ctk.Button(edit_buttons, text="Save Changes", command=save_changes).pack(side=ctk.LEFT)
   # ctk.Button(edit_buttons, text="Delete Selected", command=delete_selected).pack(side=ctk.LEFT)
#
    #ctk.Button(dashboard, text="Close Dashboard", command=dashboard.destroy).pack(pady=10)

    #reset_fields() 
	#

def login_popup(parent):
	popup = ctk.CTkToplevel(parent)
	popup.title("Login") # Set the title of the popup window
	popup.geometry("500x400") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	ctk.CTkLabel(popup, text="Please enter your login credentials.", font=APP_FONT).pack(expand=True)
	
	ctk.CTkLabel(popup, text="Username:", font=APP_FONT).pack(expand=False)
	username_entry = ctk.CTkEntry(popup, font=APP_FONT)
	username_entry.pack(expand=False)

	ctk.CTkLabel(popup, text="Password:", font=APP_FONT).pack(expand=False)
	password_entry = ctk.CTkEntry(popup, show="*", font=APP_FONT)
	password_entry.pack(expand=False)
	show_password = ctk.BooleanVar(master=popup, value=False)
	ctk.CTkCheckBox(
		popup,
		text="Show password",
		variable=show_password,
		command=lambda: password_entry.configure(
			show="" if show_password.get() else "*"
		),
		font=APP_FONT,
	).pack()


	login_status = ctk.CTkLabel(popup, text="", font=APP_FONT)
	login_status.pack()

	def login():
		username = username_entry.get().strip().lower()
		user = authenticate_user(username, password_entry.get())
		if user is None:
			login_status.configure(text="Invalid username or password.", text_color="red")
			return
		launch_error = launch_dashboard()
		if launch_error:
			login_status.configure(text=launch_error, text_color="red")
			return
		popup.destroy()

	ctk.CTkButton(popup, text="Login", command=login, font=APP_FONT).pack(pady=(10, 5))
	ctk.CTkButton(popup, text="Close", command=popup.destroy, font=APP_FONT).pack(pady=(0, 15)) # Button

if __name__ == "__main__":
	show_popup()
