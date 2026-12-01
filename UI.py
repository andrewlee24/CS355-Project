
from pdb import run
import tkinter as tk
import sqlite3

connection = sqlite3.connect('users.db')
cursor = connection.cursor()
cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name TEXT,
                    last_name TEXT,
                    email TEXT UNIQUE,
                    password TEXT
                )''')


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

	tk.Label(popup, text="Email:").pack(expand=False)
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


	#Checking if passwords match so you remember it.
	def check_password_match():
		password = password_entry.get()
		confirm_password = confirm_password_entry.get()
		if password and password == confirm_password:
			popup.destroy()
			login_popup()
			return True
		password_status.config(
			text="Passwords do not match. Please try again.",
			fg="red",
		)
		return False

	tk.Button(popup, text="Register", command=check_password_match).pack(pady=(10, 5))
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


		#Have password match whats in the database and if it does not match then it will say that the password is incorrect.


	tk.Button(popup, text="Login", command=lambda: print("Login button clicked")).pack(pady=(10, 5)) # Login Button
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

if __name__ == "__main__":
	show_popup()
