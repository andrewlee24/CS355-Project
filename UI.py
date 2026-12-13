
import hashlib
import hmac
import os
from pathlib import Path
import customtkinter as ctk
import sqlite3

from Dashboard import show_dashboard

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")
APP_FONT = ("Arial", 12)

# Creating the database table and preserving existing email values as usernames.
def initialize_user_database(db_connection):
	db_connection.execute("PRAGMA foreign_keys = ON")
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
	db_connection.execute('''CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
                    kind TEXT NOT NULL CHECK (kind IN ('Paycheck', 'Expense')),
                    transaction_date TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    amount TEXT NOT NULL
                )''')
	db_connection.execute('''CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    target_amount TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    progress_amount TEXT NOT NULL DEFAULT '0.00'
                )''')
	goal_columns = {
		row[1] for row in db_connection.execute("PRAGMA table_info(goals)")
	}
	if "progress_amount" not in goal_columns:
		db_connection.execute(
			"ALTER TABLE goals ADD COLUMN progress_amount "
			"TEXT NOT NULL DEFAULT '0.00'"
		)
	db_connection.execute(
		"CREATE INDEX IF NOT EXISTS idx_transactions_username_id "
		"ON transactions (username, id)"
	)
	db_connection.execute(
		"CREATE INDEX IF NOT EXISTS idx_goals_username_id "
		"ON goals (username, id)"
	)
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


def launch_dashboard(parent, username):
	show_dashboard(parent, username, connection)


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
		launch_dashboard(parent, user[2])
		popup.destroy()

	ctk.CTkButton(popup, text="Login", command=login, font=APP_FONT).pack(pady=(10, 5))
	ctk.CTkButton(popup, text="Close", command=popup.destroy, font=APP_FONT).pack(pady=(0, 15)) # Button
	popup.bind("<Return>", lambda event: login())

if __name__ == "__main__":
	show_popup()
