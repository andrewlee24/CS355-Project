
import hashlib
import hmac
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
import sqlite3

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
	if "email" in columns and "username" not in columns:
		db_connection.execute("ALTER TABLE users RENAME COLUMN email TO username")
	db_connection.commit()


connection = sqlite3.connect(Path(__file__).resolve().with_name("users.db"))
initialize_user_database(connection)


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
	popup = tk.Tk()
	popup.title("Login/Register") # Set the title of the popup window
	popup.geometry("300x300") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	tk.Label(popup, text="Thank you for using our application!").pack(expand=True)
	tk.Label(popup, text="Please login using your credentials.").pack(expand=False)
	tk.Label(popup, text="If you don't have an account, please register.").pack(expand=True)


	open_btn = tk.Button(popup, text="Login", command=lambda: login_popup())
	open_btn.pack(pady=(10, 5))

	open_btn = tk.Button(popup, text="Register", command=lambda: register_popup())
	open_btn.pack(pady=(5, 5))
	
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

def register_popup():
	popup = tk.Tk()
	popup.title("Register") # Set the title of the popup window
	popup.geometry("500x400") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	tk.Label(popup, text="Please enter your registration details.").pack(expand=True)

	tk.Label(popup, text="First Name:").pack(expand=False)
	first_name_entry = tk.Entry(popup)
	first_name_entry.pack(expand=False)

	tk.Label(popup, text="Last Name:").pack(expand=False)
	last_name_entry = tk.Entry(popup)
	last_name_entry.pack(expand=False)

	tk.Label(popup, text="Username:").pack(expand=False)
	username_entry = tk.Entry(popup)
	username_entry.pack(expand=False)

	tk.Label(popup, text="Password:").pack(expand=False)
	password_entry = tk.Entry(popup, show="*")
	password_entry.pack(expand=False)

	tk.Label(popup, text="Confirm Password:").pack(expand=False)
	confirm_password_entry = tk.Entry(popup, show="*")
	confirm_password_entry.pack(expand=False)

	show_passwords = tk.BooleanVar(master=popup, value=False)

	def toggle_password_visibility():
		show = "" if show_passwords.get() else "*"
		password_entry.config(show=show)
		confirm_password_entry.config(show=show)

	tk.Checkbutton(
		popup,
		text="Show passwords",
		variable=show_passwords,
		command=toggle_password_visibility,
	).pack()


	password_status = tk.Label(popup)
	password_status.pack()


	def register():
		first_name = first_name_entry.get().strip()
		last_name = last_name_entry.get().strip()
		username = username_entry.get().strip().lower()
		password = password_entry.get()
		confirm_password = confirm_password_entry.get()

		if not all((first_name, last_name, username, password, confirm_password)):
			password_status.config(text="Please fill in all fields.", fg="red")
			return
		if password != confirm_password:
			password_status.config(text="Passwords do not match. Please try again.", fg="red")
			return
		if not create_user(first_name, last_name, username, password):
			password_status.config(text="That username is already taken.", fg="red")
			return

		popup.destroy()
		login_popup()

	tk.Button(popup, text="Register", command=register).pack(pady=(10, 5))
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

def login_popup():
	popup = tk.Tk()
	popup.title("Login") # Set the title of the popup window
	popup.geometry("500x400") # Set the size of the popup window
	popup.resizable(True, True) # Allow the window to be resizable

	tk.Label(popup, text="Please enter your login credentials.").pack(expand=True)
	
	tk.Label(popup, text="Username:").pack(expand=False)
	username_entry = tk.Entry(popup)
	username_entry.pack(expand=False)

	tk.Label(popup, text="Password:").pack(expand=False)
	password_entry = tk.Entry(popup, show="*")
	password_entry.pack(expand=False)
	show_password = tk.BooleanVar(master=popup, value=False)
	tk.Checkbutton(
		popup,
		text="Show password",
		variable=show_password,
		command=lambda: password_entry.config(
			show="" if show_password.get() else "*"
		),
	).pack()


	login_status = tk.Label(popup)
	login_status.pack()

	def login():
		username = username_entry.get().strip().lower()
		user = authenticate_user(username, password_entry.get())
		if user is None:
			login_status.config(text="Invalid username or password.", fg="red")
			return
		launch_error = launch_dashboard()
		if launch_error:
			login_status.config(text=launch_error, fg="red")
			return
		popup.destroy()

	tk.Button(popup, text="Login", command=login).pack(pady=(10, 5))
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

if __name__ == "__main__":
	show_popup()
