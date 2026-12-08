import customtkinter as ctk
from datetime import date
from decimal import Decimal, InvalidOperation


def show_dashboard(parent):
   

    dashboard = ctk.Toplevel(parent)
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
        history.delete(0, ctk.END)

        for kind, (transaction_date, description, amount) in transactions:
            if kind == "Expense":
                spending += amount
                sign = "-"
            else:
                income += amount
                sign = "+"

            label = description or kind
            history.insert(ctk.END, f"{transaction_date}   {label}   {sign}${amount:,.2f}")

        income_label.config(text=f"Income: ${income:,.2f}")
        spending_label.config(text=f"Spending: ${spending:,.2f}")
        remaining_label.config(text=f"Remaining: ${income - spending:,.2f}")

    def reset_fields():
        date_entry.delete(0, ctk.END)
        date_entry.insert(0, date.today().isoformat())
        description_entry.delete(0, ctk.END)
        amount_entry.delete(0, ctk.END)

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
        date_entry.delete(0, ctk.END)
        date_entry.insert(0, transaction_date.isoformat())
        description_entry.delete(0, ctk.END)
        description_entry.insert(0, description)
        amount_entry.delete(0, ctk.END)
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

    ctk.CTkLabel(dashboard, text="Budget Dashboard", font=("Arial", 20)).pack(pady=15)

    income_label = ctk.CTkLabel(dashboard, text="Income: $0.00")
    income_label.pack()
    spending_label = ctk.CTkLabel(dashboard, text="Spending: $0.00")
    spending_label.pack()
    remaining_label = ctk.CTkLabel(dashboard, text="Remaining: $0.00")
    remaining_label.pack()

    ctk.CTkLabel(dashboard, text="Date (YYYY-MM-DD)").pack(pady=(15, 0))
    date_entry = ctk.CTkEntry(dashboard)
    date_entry.pack(pady=4)

    ctk.CTkLabel(dashboard, text="Description (optional)").pack()
    description_entry = ctk.CTkEntry(dashboard, width=35)
    description_entry.pack(pady=4)

    ctk.CTkLabel(dashboard, text="Amount").pack()
    amount_entry = ctk.CTkEntry(dashboard)
    amount_entry.pack(pady=4)

    add_buttons = ctk.CTkFrame(dashboard)
    add_buttons.pack(pady=5)
    ctk.CTkButton(
        add_buttons, text="Add Paycheck", command=lambda: add_transaction("Paycheck")
    ).pack(side=ctk.LEFT)
    ctk.CTkButton(
        add_buttons, text="Add Expense", command=lambda: add_transaction("Expense")
    ).pack(side=ctk.LEFT)

    status_label = ctk.CTkLabel(dashboard, text="")
    status_label.pack(pady=5)

    ctk.CTkLabel(dashboard, text="Transaction History").pack(pady=(10, 5))
    history = ctk.CTkListbox(dashboard, height=6, width=60, exportselection=False)
    history.pack()
    history.bind("<<ListboxSelect>>", load_selected_transaction)

    edit_buttons = ctk.CTkFrame(dashboard)
    edit_buttons.pack(pady=5)
    ctk.CTkButton(edit_buttons, text="Save Changes", command=save_changes).pack(side=ctk.LEFT)
    ctk.CTkButton(edit_buttons, text="Delete Selected", command=delete_selected).pack(side=ctk.LEFT)

    ctk.CTkButton(dashboard, text="Close Dashboard", command=dashboard.destroy).pack(pady=10)

    reset_fields()
