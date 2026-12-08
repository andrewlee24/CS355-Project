import tkinter as tk
import sqlite3

connection = sqlite3.connect('users.db')
cursor = connection.cursor()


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

	while True:
		password = password_entry.get()
		confirm_password = confirm_password_entry.get()
		if password != confirm_password:
			tk.Label(popup, text="Passwords do not match. Please try again.", fg="red").pack()
			break
		else:
			break


	tk.Button(popup, text="Register", command=lambda: 
	          print("Register button clicked")).pack(pady=(10, 5)) # Register Button
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

def show_dashboard(parent):
    from datetime import date
    from decimal import Decimal, InvalidOperation

    dashboard = tk.Toplevel(parent)
    dashboard.title("Dashboard")
    dashboard.geometry("650x650")

    transactions = []

    def read_fields():
        date_text = date_entry.get().strip()
        try:
            transaction_date = date.fromisoformat(date_text)
            if transaction_date.isoformat() != date_text:
                raise ValueError
        except ValueError:
            status_label.config(text="Enter a valid date in YYYY-MM-DD format.", fg="red")
            return None

        try:
            amount = Decimal(amount_entry.get().strip())
            if not amount.is_finite() or amount <= 0:
                raise ValueError
            rounded_amount = amount.quantize(Decimal("0.01"))
            if amount != rounded_amount:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.config(text="Enter a positive amount like 25.50.", fg="red")
            return None

        description = description_entry.get().strip()
        return transaction_date, description, rounded_amount

    def refresh_dashboard():
        income = Decimal("0.00")
        spending = Decimal("0.00")
        history.delete(0, tk.END)

        for kind, (transaction_date, description, amount) in transactions:
            if kind == "Expense":
                spending += amount
                sign = "-"
            else:
                income += amount
                sign = "+"

            label = description or kind
            history.insert(tk.END, f"{transaction_date}   {label}   {sign}${amount:,.2f}")

        income_label.config(text=f"Income: ${income:,.2f}")
        spending_label.config(text=f"Spending: ${spending:,.2f}")
        remaining_label.config(text=f"Remaining: ${income - spending:,.2f}")

    def reset_fields():
        date_entry.delete(0, tk.END)
        date_entry.insert(0, date.today().isoformat())
        description_entry.delete(0, tk.END)
        amount_entry.delete(0, tk.END)

    def add_transaction(kind):
        fields = read_fields()
        if fields is None:
            return

        transactions.insert(0, (kind, fields))
        refresh_dashboard()
        reset_fields()
        status_label.config(text=f"{kind} added.", fg="green")

    def load_selected_transaction(_event):
        selected = history.curselection()
        if not selected:
            return

        kind, (transaction_date, description, amount) = transactions[selected[0]]
        date_entry.delete(0, tk.END)
        date_entry.insert(0, transaction_date.isoformat())
        description_entry.delete(0, tk.END)
        description_entry.insert(0, description)
        amount_entry.delete(0, tk.END)
        amount_entry.insert(0, f"{amount:.2f}")
        status_label.config(
            text=f"{kind} selected. Edit the fields and click Save Changes.",
            fg="black",
        )

    def save_changes():
        selected = history.curselection()
        if not selected:
            status_label.config(text="Select a transaction to edit.", fg="red")
            return

        fields = read_fields()
        if fields is None:
            return

        index = selected[0]
        kind, _ = transactions[index]
        transactions[index] = (kind, fields)
        refresh_dashboard()
        reset_fields()
        status_label.config(text="Changes saved for this session.", fg="green")

    def delete_selected():
        selected = history.curselection()
        if not selected:
            status_label.config(text="Select a transaction to delete.", fg="red")
            return

        del transactions[selected[0]]
        refresh_dashboard()
        reset_fields()
        status_label.config(text="Transaction deleted.", fg="green")

    tk.Label(dashboard, text="Budget Dashboard", font=("Arial", 20)).pack(pady=15)

    income_label = tk.Label(dashboard, text="Income: $0.00")
    income_label.pack()
    spending_label = tk.Label(dashboard, text="Spending: $0.00")
    spending_label.pack()
    remaining_label = tk.Label(dashboard, text="Remaining: $0.00")
    remaining_label.pack()

    tk.Label(dashboard, text="Date (YYYY-MM-DD)").pack(pady=(15, 0))
    date_entry = tk.Entry(dashboard)
    date_entry.pack(pady=4)

    tk.Label(dashboard, text="Description (optional)").pack()
    description_entry = tk.Entry(dashboard, width=35)
    description_entry.pack(pady=4)

    tk.Label(dashboard, text="Amount").pack()
    amount_entry = tk.Entry(dashboard)
    amount_entry.pack(pady=4)

    add_buttons = tk.Frame(dashboard)
    add_buttons.pack(pady=5)
    tk.Button(
        add_buttons, text="Add Paycheck", command=lambda: add_transaction("Paycheck")
    ).pack(side=tk.LEFT)
    tk.Button(
        add_buttons, text="Add Expense", command=lambda: add_transaction("Expense")
    ).pack(side=tk.LEFT)

    status_label = tk.Label(dashboard, text="")
    status_label.pack(pady=5)

    tk.Label(dashboard, text="Transaction History").pack(pady=(10, 5))
    history = tk.Listbox(dashboard, height=6, width=60, exportselection=False)
    history.pack()
    history.bind("<<ListboxSelect>>", load_selected_transaction)

    edit_buttons = tk.Frame(dashboard)
    edit_buttons.pack(pady=5)
    tk.Button(edit_buttons, text="Save Changes", command=save_changes).pack(side=tk.LEFT)
    tk.Button(edit_buttons, text="Delete Selected", command=delete_selected).pack(side=tk.LEFT)

    tk.Button(dashboard, text="Close Dashboard", command=dashboard.destroy).pack(pady=10)

    reset_fields()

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

	tk.Button(popup, text="Login", command=lambda: show_dashboard(popup)).pack(pady=(10, 5)) # Login Button
	tk.Button(popup, text="Close", command=popup.destroy).pack(pady=(0, 15)) # Button

	popup.mainloop()

if __name__ == "__main__":
	show_popup()
